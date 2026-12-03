"""Create the clean, geometry-only Rhino sample from the user's v03 working model."""
import argparse
import rhino3dm as r


def meshes(g, layer):
    if isinstance(g, r.Mesh):
        yield g
    elif isinstance(g, r.Brep) and layer.startswith('REFINEMENT_'):
        # All added non-mesh parts are rectangular prisms, some rotated in plan.
        points = [v.Location for v in g.Vertices]
        import math
        z = min(p.Z for p in points)
        top = max(p.Z for p in points)
        ring = [(p.X, p.Y) for p in points if abs(p.Z - z) < 1e-8]
        if len(ring) != 4:
            raise ValueError('Expected rectangular detail prism')
        cx, cy = (sum(t[i] for t in ring) / 4 for i in (0, 1))
        ring.sort(key=lambda p: math.atan2(p[1] - cy, p[0] - cx))
        mesh = r.Mesh()
        for h in (z, top):
            for x, y in ring:
                mesh.Vertices.Add(x, y, h)
        for f in [(3,2,1,0),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7),(4,5,6,7)]:
            mesh.Faces.AddFace(*f)
        yield mesh
    elif isinstance(g, r.Brep):
        for face in g.Faces:
            yield face.GetMesh(r.MeshType.Render)
    elif isinstance(g, r.Extrusion):
        yield g.GetMesh(r.MeshType.Render)


def main():
    from pathlib import Path
    p = argparse.ArgumentParser()
    p.add_argument('source', type=Path)
    p.add_argument('sample', type=Path)
    a = p.parse_args()
    if a.sample.exists():
        p.error('sample exists')
    m = r.File3dm.Read(str(a.source))
    if m is None:
        p.error('source cannot be read')
    out = r.File3dm()
    out.Settings.ModelUnitSystem = m.Settings.ModelUnitSystem
    indices = {}
    for obj in m.Objects:
        layer = m.Layers[obj.Attributes.LayerIndex].FullPath
        if layer == '轮廓线':
            kind = 'Scene'
        elif layer.startswith('REFINEMENT_COTAI_') and '::' in layer:
            kind = 'Connector' if 'V03::' in layer else 'Details'
        else:
            continue
        g = obj.Geometry
        geo = [mm for mm in meshes(g,layer) if mm is not None and len(mm.Faces)]
        if not geo:
            continue
        if kind not in indices:
            layer_new = r.Layer()
            layer_new.Name = kind
            indices[kind] = out.Layers.Add(layer_new)
        at = r.ObjectAttributes()
        at.LayerIndex = indices[kind]
        at.ColorSource = r.ObjectColorSource.ColorFromObject
        rgb = obj.Attributes.ObjectColor[:3]
        if kind == 'Scene':
            b = g.GetBoundingBox()
            rgb = ((208,191,161) if rgb == (255,191,191) else (199,193,176)) if b.Max.Z > 0.04 else {(63,63,255):(153,163,168),(0,255,255):(111,174,186),(63,191,191):(111,174,186),(0,127,0):(151,170,137)}.get(rgb,(176,182,166))
        at.ObjectColor = (*rgb,255)
        merged = r.Mesh()
        for mm in geo:
            merged.Append(mm)
        merged.Translate(r.Vector3d(119,0,0))
        out.Objects.AddMesh(merged, at)
    if set(indices) != {'Scene','Details','Connector'} or not out.Write(str(a.sample),8):
        raise SystemExit('Failed creating a complete sample')
    check = r.File3dm.Read(str(a.sample))
    assert not check.EmbeddedFilePaths() and len(check.Objects) == len(out.Objects)
    print(f'{len(check.Objects)} objects, no embedded images: {a.sample}')


if __name__ == '__main__':
    main()
