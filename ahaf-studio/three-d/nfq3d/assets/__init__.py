"""Reusable procedural assets: each takes real dimensions in metres and returns Blender objects."""
import bmesh
import bpy


def mesh_object(sc, name, verts, faces, mat=None, parent=None, smooth=False, mats=None, face_mats=None, uvs=None):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in verts], [], [tuple(f) for f in faces])
    me.validate()
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    for m in (mats or ([mat] if mat else [])):
        me.materials.append(m)
    if face_mats is not None:
        for p, i in zip(me.polygons, face_mats):
            p.material_index = i
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    if uvs is not None:  # one (u, v) per vertex, kept per loop
        lay = me.uv_layers.new(name="UVMap")
        for lp in me.loops:
            lay.data[lp.index].uv = uvs[lp.vertex_index]
    ob = bpy.data.objects.new(name, me)
    sc.collection.objects.link(ob)
    if parent is not None:
        ob.parent = parent
    return ob


def box(sc, name, x0, x1, y0, y1, z0, z1, mat, parent=None):
    """Axis-aligned box from its extents (metres, in the parent's space)."""
    v = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
    f = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    return mesh_object(sc, name, v, f, mat, parent)


def cylinder(sc, name, x, y, z0, z1, r, mat, parent=None, n=16):
    import math
    v = [(x + r * math.cos(2 * math.pi * i / n), y + r * math.sin(2 * math.pi * i / n), z) for z in (z0, z1) for i in range(n)]
    f = [tuple(range(n))[::-1], tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    return mesh_object(sc, name, v, f, mat, parent)
