import FreeCAD, Part, os, sys, math, Mesh, MeshPart, subprocess

class SlcrDoc:
    def __init__(self):
        self.doc=FreeCAD.ActiveDocument
        if not self.doc:
            raise Exception("No document open to slice")

    def hasInvisibleParent(self, o, ptypes):
        for parent in o.InList:
            if parent.TypeId in ptypes:
                if not parent.ViewObject.isVisible():
                    return True

                # PartDesign::Body cannot be nested with respect to visibility, but
                # may be a parent as part of a BaseFeature relationship, so for the
                # recursive check we only check App::Part which can be nested.
                if self.hasInvisibleParent(parent, ("App::Part",)):
                    return True

        return False

    def getVisibleObjects(self):
        visibleObjs=[]
        for obj in self.doc.Objects:
            if obj.TypeId!="App::Part" and obj.TypeId!="PartDesign::Body":
                if obj.ViewObject.isVisible() and not self.hasInvisibleParent(obj, ("App::Part","PartDesign::Body")):
                    visibleObjs.append(obj)

        return visibleObjs

    def exportVisible(self):
        if self.doc.FileName=="":
            raise Exception("Please save the document first to give it a filename.")


        # TODO: These should be configurable parameters
        degrees = 3
        millimeters = 0.1

        angl = degrees * math.pi/180

        visibleObjs=self.getVisibleObjects()
        if not len(visibleObjs):
            raise Exception("No visible objects to export")

#        for obj in visibleObjs:
#            print(obj.Name)

        mesh = Mesh.Mesh()
        for obj in visibleObjs:
            # Don't spam console with missing attribute errors for "Shape"
            if not hasattr(obj, "Shape"):
                continue

            try:
                shape = obj.Shape.copy(False)
                shape.Placement= obj.getGlobalPlacement()
                # See Mesh Design workbench => Tesselate shape => Standard
                # LinearDeflection is "Surface deviation"
                # AngularDeflection is "Angular deviation" but in radians (i.e. 3.14159 is 180°)
                mesh2 = MeshPart.meshFromShape(Shape=shape, LinearDeflection=millimeters, AngularDeflection=angl, Relative=False)
                mesh = mesh.unite(mesh2)
            except:
                print(obj.Name, sys.exc_info()[1])

        mesh.write(Filename=self.getStlFileName())

    def _sanitizeName(self, name):
        bad = '<>:"/\\|?*'
        out = "".join("_" if c in bad else c for c in name).strip()
        return out or "Body"

    def _orientByLargestFlatArea(self, shape):
        """Orient shape for optimal FDM 3D printing: maximize bed contact, minimize overhangs & CoM height."""
        planes = []
        all_faces = []
        for f in shape.Faces:
            u0, u1, v0, v1 = f.ParameterRange
            try:
                n = f.normalAt((u0 + u1) / 2.0, (v0 + v1) / 2.0)
            except Exception:
                continue
            if n.Length < 1e-6:
                continue
            n.normalize()
            d = n.dot(f.CenterOfMass)
            all_faces.append((n, d, f.Area))
            if isinstance(f.Surface, Part.Plane):
                planes.append((n, d, f.Area))

        if not planes:
            return shape.copy(False)

        # Only consider planar faces with meaningful area (>= 50 mm^2, or fallback to all if tiny part)
        big_planes = [p for p in planes if p[2] >= 50.0] or planes

        candidates = []
        for n, d, area in big_planes:
            for c in candidates:
                if c["n"].dot(n) > 0.9998:
                    c["items"].append((d, area))
                    break
            else:
                candidates.append({"n": n, "items": [(d, area)]})

        com = shape.Solids[0].CenterOfMass if getattr(shape, "Solids", None) else shape.BoundBox.Center
        down = FreeCAD.Vector(0, 0, -1)
        best_score = -1e18
        best_n = down

        for c in candidates:
            n = c["n"]
            # Use ALL planar faces with this normal to compute exact bed-contact area
            matching_d = [d for fn, d, _ in planes if fn.dot(n) > 0.9998]
            max_d = max(matching_d)
            contact_area = sum(a for fn, d, a in planes if fn.dot(n) > 0.9998 and abs(d - max_d) < 0.05)

            overhang_area = 0.0
            for fn, fd, fa in all_faces:
                if fn.dot(n) > 0.50 and (max_d - fd) > 0.05:
                    overhang_area += fa

            com_z = max_d - n.dot(com)
            # Small bonus for axis-aligned normals so minor angled chamfers don't tilt orthogonal parts
            axis_bonus = 50.0 if max(abs(n.x), abs(n.y), abs(n.z)) > 0.999 else 0.0
            score = contact_area + axis_bonus - 1.5 * overhang_area - 5.0 * com_z
            if score > best_score:
                best_score = score
                best_n = n

        s = shape.copy(False)
        if best_n.dot(down) < 0.9998:
            if best_n.dot(down) < -0.9998:
                rot = FreeCAD.Rotation(FreeCAD.Vector(1, 0, 0), 180.0)
            else:
                rot = FreeCAD.Rotation(best_n, down)
            s.rotate(FreeCAD.Vector(0, 0, 0), rot.Axis, math.degrees(rot.Angle))
        return s

    def getExportBodies(self):
        bodies = []
        for obj in self.doc.Objects:
            if obj.TypeId == "PartDesign::Body":
                if hasattr(obj, "Shape") and not obj.Shape.isNull() and obj.Shape.Volume > 1e-6:
                    bodies.append(obj)
        if not bodies:
            # Fallback for PrintPlate or STEP-imported documents containing Part::Feature solids
            for obj in self.doc.Objects:
                if obj.TypeId == "Part::Feature":
                    if hasattr(obj, "Shape") and not obj.Shape.isNull() and obj.Shape.Volume > 1e-6:
                        bodies.append(obj)
        return bodies

    def makeBodiesVisible(self):
        for obj in self.doc.Objects:
            if not hasattr(obj, "ViewObject") or not obj.ViewObject:
                continue
            if obj.TypeId in ("PartDesign::Body", "Part::Feature"):
                obj.ViewObject.Visibility = True
                if getattr(obj, "Tip", None) and getattr(obj.Tip, "ViewObject", None):
                    obj.Tip.ViewObject.Visibility = True
            elif obj.TypeId in ("Sketcher::SketchObject", "App::Origin", "App::Plane", "App::Line"):
                obj.ViewObject.Visibility = False

    def getStlFolder(self):
        preferences = FreeCAD.ParamGet("User parameter:BaseApp/Preferences/Mod/slcr")
        stlPath = preferences.GetString('stlExportPath').strip()
        if stlPath:
            os.makedirs(stlPath, exist_ok=True)
            return stlPath

        doc_dir = ""
        if self.doc.FileName:
            doc_dir = os.path.dirname(self.doc.FileName)
        elif getattr(self.doc, "Comment", "") and os.path.isdir(self.doc.Comment):
            doc_dir = self.doc.Comment

        if not doc_dir:
            raise Exception("Please save the document first to give it a folder for STL export.")

        out_dir = os.path.join(doc_dir, "STL")
        os.makedirs(out_dir, exist_ok=True)
        return out_dir

    def exportEachBody(self, center_on_plate=True):
        bodies = self.getExportBodies()
        if not bodies:
            raise Exception("No PartDesign::Body or Part::Feature solids found to export.")

        self.makeBodiesVisible()
        out_dir = self.getStlFolder()
        angl = 3.0 * math.pi / 180.0
        millimeters = 0.05

        exported = []
        used_names = {}
        for body in bodies:
            base = self._sanitizeName(body.Label or body.Name)
            count = used_names.get(base, 0) + 1
            used_names[base] = count
            fname = f"{base}.stl" if count == 1 else f"{base}_{count}.stl"
            fpath = os.path.join(out_dir, fname)

            shape = self._orientByLargestFlatArea(body.Shape)
            if center_on_plate:
                bb = shape.BoundBox
                cx = (bb.XMin + bb.XMax) / 2.0
                cy = (bb.YMin + bb.YMax) / 2.0
                shape.translate(FreeCAD.Vector(-cx, -cy, -bb.ZMin))

            mesh = MeshPart.meshFromShape(
                Shape=shape,
                LinearDeflection=millimeters,
                AngularDeflection=angl,
                Relative=False,
            )
            mesh.write(Filename=fpath)
            exported.append(fpath)

        return out_dir, exported

    def arrangeBodiesOnPlate(self, spacing=10.0, max_row_width=220.0):
        bodies = self.getExportBodies()
        if not bodies:
            raise Exception("No PartDesign::Body solids found to arrange.")

        plate_doc = FreeCAD.newDocument(f"{self.doc.Name}_PrintPlate")
        if self.doc.FileName:
            plate_doc.Comment = os.path.dirname(self.doc.FileName)
        x_cursor = 0.0
        y_cursor = 0.0
        row_depth = 0.0

        for body in bodies:
            shape = self._orientByLargestFlatArea(body.Shape)
            bb = shape.BoundBox
            w = bb.XLength
            d = bb.YLength

            if x_cursor > 0.0 and (x_cursor + w) > max_row_width:
                x_cursor = 0.0
                y_cursor += row_depth + spacing
                row_depth = 0.0

            shape.translate(FreeCAD.Vector(x_cursor - bb.XMin, y_cursor - bb.YMin, -bb.ZMin))
            part_obj = plate_doc.addObject("Part::Feature", body.Name)
            part_obj.Label = body.Label
            part_obj.Shape = shape
            if getattr(part_obj, "ViewObject", None) and getattr(body, "ViewObject", None):
                part_obj.ViewObject.ShapeColor = body.ViewObject.ShapeColor
                part_obj.ViewObject.Visibility = True

            x_cursor += w + spacing
            if d > row_depth:
                row_depth = d

        plate_doc.recompute()
        return plate_doc, len(bodies)

    def getStlFileName(self):
        if self.doc.FileName=="":
            raise Exception("Please save the document first to give it a filename.")

        dir, name = os.path.split(self.doc.FileName)
        name = os.path.splitext(name)[0]+".stl"
        
        preferences = FreeCAD.ParamGet("User parameter:BaseApp/Preferences/Mod/slcr")
        stlPath = preferences.GetString('stlExportPath').strip()
        if stlPath:
            dir = stlPath
        
        return os.path.join(dir, name)

    def getGcodeFileName(self):
        if self.doc.FileName=="":
            raise Exception("Please save the document first to give it a filename.")

        return os.path.splitext(self.doc.FileName)[0]+".gcode"

    def generateGcode(self):
        preferences=FreeCAD.ParamGet("User parameter:BaseApp/Preferences/Mod/slcr")
        slic3rPath=preferences.GetString('slic3rPath')
        if not slic3rPath.strip():
            raise Exception("Please set the path to the slic3r executable in preferences")

        slic3rIniPath=preferences.GetString('slic3rIniPath')
        if not slic3rIniPath.strip():
            raise Exception("Please set the path to the slic3r profile .ini in preferences")

        slic3rOpts=[
            slic3rPath,
            "--no-gui",
            "--load",
            slic3rIniPath,
            self.getStlFileName(),
            "--output",
            self.getGcodeFileName()
        ]

        subprocess.check_output(slic3rOpts)
