import FreeCAD, Part, json, os, sys, time

step_path = sys.argv[1]
output_dir = sys.argv[2]
os.makedirs(output_dir, exist_ok=True)

shape = Part.read(step_path)
print(f"SubShapes: {len(shape.SubShapes)}")

# Analyze each open shell
shells = []
def scan(obj, depth=0):
    if obj.ShapeType == 'Shell':
        bb = obj.BoundBox
        faces = len(obj.Faces) if hasattr(obj, 'Faces') else 0
        shells.append({
            'faces': faces,
            'size': [round(bb.XLength, 1), round(bb.YLength, 1), round(bb.ZLength, 1)],
            'center': [round((bb.XMin+bb.XMax)/2, 1),
                       round((bb.YMin+bb.YMax)/2, 1),
                       round((bb.ZMin+bb.ZMax)/2, 1)],
            'volume_approx': round(bb.XLength*bb.YLength*bb.ZLength, 1),
        })
    if hasattr(obj, 'SubShapes'):
        for ss in obj.SubShapes:
            scan(ss, depth+1)

scan(shape)

# Sort by bbox volume
shells.sort(key=lambda s: -s['volume_approx'])

print(f"\nTotal shells: {len(shells)}")
print(f"\n=== Top 30 by bbox volume ===")
for i, s in enumerate(shells[:30]):
    print(f"  {s['faces']:4d}f  {s['volume_approx']:10.0f}mm³  "
          f"({s['size'][0]:6.0f}, {s['size'][1]:6.0f}, {s['size'][2]:6.0f})mm")

# Face count distribution
from collections import Counter
fc_dist = Counter(s['faces'] for s in shells)
print(f"\nFace count distribution (top):")
for fc, count in sorted(fc_dist.items(), reverse=True)[:20]:
    print(f"  {fc:4d} faces: {count:3d} shells")

with open(os.path.join(output_dir, 'shells.json'), 'w') as f:
    json.dump(shells, f, indent=2)
print(f"\nSaved to {output_dir}/shells.json")
