import FreeCAD, Part, json, os, sys, time

step_path = sys.argv[1]
output_dir = sys.argv[2]
os.makedirs(output_dir, exist_ok=True)

print(f"Reading: {step_path}")
start = time.time()
shape = Part.read(step_path)
print(f"Read took {time.time()-start:.1f}s")
print(f"ShapeType: {shape.ShapeType}")
print(f"SubShapes: {len(shape.SubShapes)}")

# Scan for shells
closed_shells = []
open_shells = []

def scan(obj):
    st = obj.ShapeType
    if st == 'Shell':
        if hasattr(obj, 'Closed') and obj.Closed:
            closed_shells.append(obj)
        else:
            open_shells.append(obj)
    if hasattr(obj, 'SubShapes'):
        for ss in obj.SubShapes:
            scan(ss)

scan(shape)
print(f"Closed Shells: {len(closed_shells)}, Open Shells: {len(open_shells)}")

# Analyze closed shells (treat as parts)
bodies = []
for i, shell in enumerate(closed_shells):
    bb = shell.BoundBox
    faces = len(shell.Faces) if hasattr(shell, 'Faces') else 0
    bodies.append({
        'id': i,
        'type': 'closed_shell',
        'faces': faces,
        'size': [round(bb.XLength, 1), round(bb.YLength, 1), round(bb.ZLength, 1)],
        'center': [round((bb.XMin + bb.XMax) / 2, 1),
                   round((bb.YMin + bb.YMax) / 2, 1),
                   round((bb.ZMin + bb.ZMax) / 2, 1)],
        'volume_approx': round(bb.XLength * bb.YLength * bb.ZLength, 1),
    })

# Sort by size descending
bodies.sort(key=lambda b: -b['volume_approx'])

print(f"\n=== Top 25 closed shells by volume ===")
for b in bodies[:25]:
    print(f"  [{b['id']}] {b['faces']}f, bbox={b['volume_approx']:.0f}mm³, "
          f"size=({b['size'][0]:.0f}, {b['size'][1]:.0f}, {b['size'][2]:.0f})mm")

# Save
with open(os.path.join(output_dir, 'bodies.json'), 'w') as f:
    json.dump(bodies, f, indent=2)
print(f"\nSaved {len(bodies)} bodies to {output_dir}/bodies.json")
