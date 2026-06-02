import FreeCAD, Part, Mesh, os, sys, json

step_path = sys.argv[1]
output_dir = sys.argv[2]
limit = int(sys.argv[3]) if len(sys.argv) > 3 else 10

os.makedirs(output_dir, exist_ok=True)
print(f"Reading STEP (this takes ~40s)...")
shape = Part.read(step_path)

# Collect shells
shells = []
def scan(obj):
    if obj.ShapeType == 'Shell':
        shells.append(obj)
    if hasattr(obj, 'SubShapes'):
        for ss in obj.SubShapes:
            scan(ss)
scan(shape)

# Sort by bbox volume
shells.sort(key=lambda s: -(s.BoundBox.XLength * s.BoundBox.YLength * s.BoundBox.ZLength))
print(f"Total shells: {len(shells)}, exporting top {limit}")

for i, shell in enumerate(shells[:limit]):
    try:
        # Tessellate faces
        mesh_data = []
        for face in shell.Faces:
            # Tessellate each face
            verts, tris = face.tessellate(0.5)  # 0.5mm tolerance
            # Build mesh
            offset = len(mesh_data)
            for v in verts:
                mesh_data.append(v)
        # Create mesh from faces
        m = Mesh.Mesh()
        for face in shell.Faces:
            verts, tris = face.tessellate(0.5)
            for tri in tris:
                m.addFacet(verts[tri[0]], verts[tri[1]], verts[tri[2]])
        
        filename = f"shell_{i:03d}.stl"
        filepath = os.path.join(output_dir, filename)
        m.write(filepath)
        
        bb = shell.BoundBox
        print(f"  [{i}] {filename}: {len(m.Facets)} facets, "
              f"size=({bb.XLength:.0f},{bb.YLength:.0f},{bb.ZLength:.0f})mm")
    except Exception as e:
        print(f"  [{i}] FAILED: {e}")

print(f"\nExported to {output_dir}")
