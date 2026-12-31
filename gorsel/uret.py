"""Sitedeki 3B görselleri Blender ile üretir.

blender -b --factory-startup -P gorsel/uret.py -- [ad ...]
"""

import sys
from math import atan2, cos, hypot, pi, radians, sin
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector

CIKTI = Path(__file__).resolve().parent.parent / "static" / "gorsel"
FONT = "C:/Windows/Fonts/arialbd.ttf"
RENK = dict(mavi="1463c4", koyumavi="0b3f86", sari="ffc21a", beyaz="f4f6f8", gri="aab4bd", koyu="2a3138", lastik="1d2125", cam="27435c",
            kirmizi="d8392f", yesil="16935a", turuncu="f2792b", isik="fff3cf", krem="fdfdfb", acik="dbe7f3", asfalt="566069", nane="2fa89a")
_mat = {}


def mat(ad):
    if ad not in _mat:
        m = _mat[ad] = bpy.data.materials.new(ad)
        m.use_nodes = True
        b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        h = RENK[ad]
        c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
        b.inputs["Base Color"].default_value = [x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c] + [1]
        b.inputs["Roughness"].default_value = {"cam": .08, "lastik": .75, "asfalt": .85, "gri": .3}.get(ad, .32)
        if ad == "gri":
            b.inputs["Metallic"].default_value = .5
        if ad == "isik":
            b.inputs["Emission Color"].default_value = (1, .9, .6, 1)
            b.inputs["Emission Strength"].default_value = .7
    return _mat[ad]


def bitir(o, m, bevel):
    o.data.materials.append(mat(m))
    for p in o.data.polygons:
        p.use_smooth = True
    if bevel:
        b = o.modifiers.new("b", "BEVEL")
        b.width, b.segments, b.limit_method, b.angle_limit = bevel, 4, "ANGLE", radians(28)
    w = o.modifiers.new("n", "WEIGHTED_NORMAL")
    w.keep_sharp = True
    return o


def kutu(k, b, m, bevel=.04, don=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=k, rotation=don)
    o = bpy.context.object
    o.data.transform(__import__("mathutils").Matrix.Diagonal((*b, 1)))
    return bitir(o, m, min(bevel, min(b) * .45))


def silindir(k, r, h, m, eksen="y", bevel=.02, n=48):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=h, location=k, vertices=n, rotation={"y": (pi / 2, 0, 0), "x": (0, pi / 2, 0), "z": (0, 0, 0)}[eksen])
    return bitir(bpy.context.object, m, min(bevel, h * .4))


def boru(a, b, r, m):
    a, b = Vector(a), Vector(b)
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=(b - a).length + r, location=(a + b) / 2, vertices=24)
    o = bpy.context.object
    o.rotation_mode, o.rotation_quaternion = "QUATERNION", (b - a).to_track_quat("Z", "Y")
    return bitir(o, m, r * .4)


def halka(k, r, kalin, m, eksen="y"):
    bpy.ops.mesh.primitive_torus_add(location=k, major_radius=r, minor_radius=kalin, major_segments=64, minor_segments=20, rotation=(pi / 2, 0, 0) if eksen == "y" else (0, 0, 0))
    return bitir(bpy.context.object, m, 0)


def profil(n, y0, y1, m, bevel=.08):
    """x-z düzlemindeki çokgeni y boyunca uzatır."""
    me = bpy.data.meshes.new("p")
    k = len(n)
    me.from_pydata([(x, y0, z) for x, z in n] + [(x, y1, z) for x, z in n], [],
                   [tuple(range(k)), tuple(range(2 * k - 1, k - 1, -1))] + [(i, i + k, (i + 1) % k + k, (i + 1) % k) for i in range(k)])
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new("p", me)
    bpy.context.collection.objects.link(o)
    return bitir(o, m, bevel)


def yazi(t, k, boy, m, don):
    c = bpy.data.curves.new("y", "FONT")
    c.body, c.size, c.align_x, c.align_y, c.extrude = t, boy, "CENTER", "CENTER", .008
    c.font = bpy.data.fonts.load(FONT, check_existing=True)
    o = bpy.data.objects.new("y", c)
    o.location, o.rotation_euler = k, don
    c.materials.append(mat(m))
    bpy.context.collection.objects.link(o)
    return o


ON = (pi / 2, 0, pi / 2)  # Yazı aracın önüne bakar
YAN = (pi / 2, 0, 0)


def teker(x, y, r, g=.24, jant="gri"):
    s = 1 if y > 0 else -1
    silindir((x, y, r), r, g, "lastik", bevel=.05)
    silindir((x, y + s * g * .5, r), r * .62, .03, jant)
    silindir((x, y + s * (g * .5 + .02), r), r * .2, .03, "koyu")


def tekerler(xs, y, r, g=.24, davlumbaz=None):
    for x in xs:
        for s in (-1, 1):
            teker(x, s * y, r, g)
            if davlumbaz:
                silindir((x, s * (davlumbaz - .01), r + .02), r * 1.2, .04, "koyu", bevel=0)


def cam_yan(n, y):
    for s in (-1, 1):
        profil(n, s * y - .012, s * y + .012, "cam", .012)


def cam_egik(a, b, g, m="cam", oran=.86):
    """a ve b (x, z) arasındaki eğik yüzeye cam koyar."""
    dx, dz = b[0] - a[0], b[1] - a[1]
    u = hypot(dx, dz)
    kutu(((a[0] + b[0]) / 2, 0, (a[1] + b[1]) / 2), (u * oran, g, .05), m, .02, (0, -atan2(dz, dx), 0))


def plaka(x, z, t="45 ASD 23", s=1):
    kutu((x, 0, z), (.03, .56, .15), "krem", .01)
    kutu((x + .012 * s, -.25 * s, z), (.02, .06, .14), "mavi", .004)
    yazi(t, (x + .02 * s, .03 * s, z), .1, "koyu", ON if s > 0 else (pi / 2, 0, -pi / 2))


def on_isik(x, y, z, b=(.06, .34, .16)):
    for s in (-1, 1):
        kutu((x, s * y, z), b, "isik", .04)


def otomobil(renk="mavi", taksi=False):
    tekerler((-1.28, 1.3), .8, .36, davlumbaz=.9)
    profil([(-2.05, .28), (-2.12, .55), (-2.06, .92), (-1.85, 1.0), (.95, 1.0), (1.95, .84), (2.12, .66), (2.12, .28)], -.9, .9, renk, .1)
    profil([(-1.95, .92), (-1.6, 1.5), (-1.3, 1.58), (-.1, 1.58), (.2, 1.5), (1.08, .92)], -.77, .77, renk, .09)
    cam_yan([(-1.62, 1.0), (-1.42, 1.44), (-.62, 1.47), (-.62, 1.0)], .775)
    cam_yan([(-.52, 1.0), (-.52, 1.47), (.08, 1.44), (.78, 1.0)], .775)
    cam_egik((.2, 1.5), (1.08, .94), 1.32)
    kutu((2.12, 0, .4), (.08, 1.66, .2), "koyu", .04)
    on_isik(2.05, .64, .72)
    kutu((2.12, 0, .66), (.04, .7, .1), "koyu", .02)
    plaka(2.18, .42)
    for s in (-1, 1):
        kutu((.72, s * .93, 1.08), (.14, .16, .13), renk, .05)
        for x in (-.78, .2):
            kutu((x - .1, s * .905, .86), (.2, .03, .04), "gri", .012)
        kutu((0, s * .9, .36), (1.7, .05, .1), "koyu", .02)
    if taksi:
        kutu((-.6, 0, 1.68), (.28, .7, .2), "krem", .05)
        yazi("TAKSİ", (-.45, 0, 1.68), .17, "koyu", ON)
        for s in (-1, 1):
            for i in range(9):
                kutu((-1.0 + i * .2, s * .905, .62 + (i % 2) * .09), (.1, .012, .09), "koyu", 0)


def kamyonet():
    tekerler((-1.45, 1.35), .84, .38, davlumbaz=.95)
    profil([(-2.35, .3), (-2.38, 1.95), (-2.25, 2.05), (.35, 2.05), (.6, 1.95), (1.35, 1.18), (2.1, 1.0), (2.28, .8), (2.28, .3)], -.95, .95, "nane", .1)
    cam_egik((.6, 1.95), (1.35, 1.18), 1.6)
    cam_yan([(.02, 1.18), (.02, 1.78), (.5, 1.78), (1.08, 1.18)], .955)
    for s in (-1, 1):
        kutu((-.12, s * .957, 1.1), (.02, .012, 1.45), "koyu", 0)
        kutu((-1.2, s * .957, 1.1), (1.9, .012, .025), "koyu", 0)
        kutu((1.0, s * 1.04, 1.25), (.13, .16, .26), "koyu", .04)
        kutu((-.35, s * .96, 1.0), (.2, .03, .05), "gri", .01)
    kutu((2.28, 0, .42), (.1, 1.8, .24), "koyu", .04)
    on_isik(2.2, .72, .86, (.1, .3, .2))
    plaka(2.35, .44)


def minibus():
    tekerler((-1.6, 1.6), .9, .4, davlumbaz=1.0)
    profil([(-2.6, .3), (-2.62, 2.25), (-2.5, 2.35), (1.0, 2.35), (1.3, 2.2), (1.95, 1.25), (2.45, 1.05), (2.55, .85), (2.55, .3)], -1.0, 1.0, "beyaz", .11)
    cam_egik((1.3, 2.2), (1.95, 1.25), 1.7)
    for a, b in ((-2.35, -1.55), (-1.45, -.65), (-.55, .25)):
        cam_yan([(a, 1.32), (a, 2.02), (b, 2.02), (b, 1.32)], 1.005)
    cam_yan([(.4, 1.32), (.4, 2.02), (1.2, 2.02), (1.65, 1.32)], 1.005)
    for s in (-1, 1):
        kutu((-.05, s * 1.005, 1.0), (4.7, .02, .16), "mavi", 0)
        kutu((1.6, s * 1.1, 1.45), (.13, .16, .3), "koyu", .04)
    kutu((2.55, 0, .44), (.1, 1.9, .26), "koyu", .04)
    on_isik(2.5, .76, .92, (.1, .32, .2))
    plaka(2.62, .46)


def otobus():
    tekerler((-2.3, 2.5), 1.08, .5, .3, davlumbaz=1.2)
    profil([(-4.2, .35), (-4.25, 2.95), (-4.1, 3.1), (4.0, 3.1), (4.2, 2.9), (4.3, 1.2), (4.3, .35)], -1.2, 1.2, "kirmizi", .13)
    cam_egik((4.2, 2.85), (4.3, 1.35), 2.15, oran=.98)
    for i in range(6):
        a = -4.0 + i * 1.22
        cam_yan([(a, 1.55), (a, 2.65), (a + 1.12, 2.65), (a + 1.12, 1.55)], 1.205)
    cam_yan([(3.4, .55), (3.4, 2.65), (4.0, 2.65), (4.05, .55)], 1.205)
    for s in (-1, 1):
        kutu((-.4, s * 1.205, 1.18), (7.4, .02, .14), "krem", 0)
        kutu((4.2, s * 1.27, 2.4), (.16, .14, .42), "koyu", .05)
    kutu((4.3, 0, .55), (.1, 2.3, .34), "koyu", .05)
    on_isik(4.31, .85, 1.0, (.08, .4, .22))
    kutu((-1.5, 0, 3.17), (2, 1.5, .2), "beyaz", .08)
    plaka(4.37, .56)


def kamyon():
    tekerler((-2.6, -1.6, 2.3), 1.02, .5, .32)
    kutu((-.4, 0, .75), (6, .9, .25), "koyu", .04)
    kutu((-1.35, 0, 2.15), (4.5, 2.3, 2.5), "krem", .06)
    for s in (-1, 1):
        kutu((-1.35, s * 1.155, 1.35), (4.4, .02, .28), "turuncu", 0)
        for x in (-2.9, -1.9, -.9, .1):
            kutu((x, s * 1.157, 2.3), (.03, .02, 2.0), "acik", 0)
    profil([(1.15, .55), (1.12, 2.75), (1.3, 2.95), (2.6, 2.95), (2.85, 2.75), (3.1, 1.55), (3.12, .55)], -1.12, 1.12, "turuncu", .12)
    cam_egik((2.85, 2.72), (3.1, 1.6), 1.95, oran=.92)
    cam_yan([(1.75, 1.6), (1.75, 2.55), (2.6, 2.55), (2.85, 1.6)], 1.125)
    for s in (-1, 1):
        kutu((2.95, s * 1.19, 2.1), (.14, .16, .55), "koyu", .05)
        silindir((2.3, s * 1.125, .52), .62, .03, "koyu", bevel=0)
    kutu((3.12, 0, .6), (.12, 2.2, .36), "koyu", .05)
    kutu((3.12, 0, 1.2), (.05, 1.3, .3), "koyu", .03)
    on_isik(3.14, .82, .85, (.08, .4, .2))
    plaka(3.2, .6)


def romork():
    tekerler((-.55, .35), .98, .36, .24)
    kutu((-.1, 0, 1.12), (3.0, 1.75, .8), "yesil", .06)
    kutu((-.1, 0, 1.53), (2.8, 1.55, .06), "koyu", .02)
    for s in (-1, 1):
        kutu((-.1, s * .98, .84), (1.6, .3, .07), "koyu", .03)
        for x in (-1.1, -.1, .9):
            kutu((x, s * .885, 1.12), (.07, .03, .74), "beyaz", .01)
        boru((1.4, s * .6, .68), (2.5, 0, .62), .05, "gri")
    kutu((0, 0, .7), (2.9, .9, .1), "koyu", .03)
    boru((2.4, 0, .62), (2.85, 0, .62), .07, "koyu")
    boru((2.35, 0, .1), (2.35, 0, .75), .05, "gri")
    silindir((2.35, 0, .12), .12, .08, "lastik")
    kutu((1.42, .55, .9), (.05, .2, .1), "kirmizi", .02)


def motosiklet():
    for x in (-.78, .82):
        halka((x, 0, .36), .28, .1, "lastik")
        silindir((x, 0, .36), .2, .07, "gri")
        silindir((x, 0, .36), .06, .2, "koyu")
    for s in (-1, 1):
        boru((.82, s * .12, .36), (.5, s * .12, 1.02), .035, "gri")
        boru((-.78, s * .12, .36), (-.2, s * .1, .45), .04, "koyu")
        boru((-.72, s * .13, .42), (-.42, s * .13, .85), .035, "kirmizi")
        boru((.46, s * .1, 1.08), (.32, s * .4, 1.16), .03, "koyu")
        boru((.32, s * .38, 1.16), (.24, s * .5, 1.14), .045, "lastik")
        boru((.42, s * .26, 1.12), (.42, s * .34, 1.34), .012, "koyu")
        silindir((.42, s * .35, 1.38), .075, .025, "koyu", "x")
    profil([(-.32, .28), (-.35, .62), (.28, .66), (.38, .4), (.2, .26)], -.16, .16, "koyu", .06)
    profil([(-.2, .7), (-.15, .98), (.1, 1.06), (.4, 1.0), (.5, .82), (.2, .68)], -.17, .17, "kirmizi", .08)
    profil([(-1.05, .92), (-1.0, 1.0), (-.6, .96), (-.12, .95), (-.12, .84), (-.6, .82)], -.14, .14, "koyu", .05)
    profil([(-1.12, .86), (-1.05, .95), (-.5, .82), (-.45, .7)], -.12, .12, "kirmizi", .04)
    profil([(.5, .72), (.82, .82), (1.12, .68), (.82, .75)], -.1, .1, "kirmizi", .02)
    silindir((.62, 0, 1.0), .13, .14, "koyu", "x")
    silindir((.7, 0, 1.0), .11, .03, "isik", "x")
    kutu((-1.12, 0, .84), (.05, .14, .07), "kirmizi", .02)
    boru((.1, -.17, .4), (-.5, -.2, .36), .035, "gri")
    boru((-.45, -.2, .36), (-.95, -.2, .48), .06, "gri")
    boru((-.05, .1, .3), (-.15, .32, .03), .02, "koyu")


def traktor():
    for s in (-1, 1):
        teker(-.75, s * .82, .82, .4, "sari")
        teker(1.35, s * .68, .46, .28, "sari")
        for i in range(18):
            a = i * pi / 9
            kutu((-.75 + cos(a) * .82, s * .82, .82 + sin(a) * .82), (.09, .42, .1), "lastik", .02, (0, -a, 0))
        profil([(-1.55, 1.2), (-1.35, 1.65), (-.75, 1.82), (-.2, 1.65), (-.05, 1.3), (-.2, 1.3), (-.35, 1.55), (-.75, 1.7), (-1.25, 1.55), (-1.42, 1.2)], s * .82 - .24, s * .82 + .24, "yesil", .03)
    profil([(-.1, .75), (-.1, 1.5), (1.5, 1.38), (1.8, 1.2), (1.8, .75)], -.38, .38, "yesil", .1)
    kutu((1.81, 0, 1.02), (.04, .56, .36), "koyu", .03)
    on_isik(1.8, .24, 1.1, (.06, .14, .1))
    kutu((.4, 0, .68), (2.2, .4, .3), "koyu", .05)
    kutu((-.7, 0, 1.0), (1.2, .9, .5), "koyu", .06)
    kutu((-.62, 0, 1.92), (1.05, 1.02, 1.0), "cam", .05)
    kutu((-.6, 0, 2.5), (1.35, 1.24, .14), "yesil", .06)
    for x in (-1.14, -.1):
        for s in (-1, 1):
            boru((x, s * .5, 1.35), (x, s * .5, 2.45), .04, "yesil")
    boru((.9, .28, 1.4), (.9, .28, 2.1), .05, "koyu")


def koni(x, y, o=1):
    kutu((x, y, .03 * o), (.42 * o, .42 * o, .06 * o), "turuncu", .02)
    for z, r1, r2, m in ((.18, .15, .115, "turuncu"), (.33, .115, .08, "krem"), (.49, .08, .035, "turuncu")):
        bpy.ops.mesh.primitive_cone_add(radius1=r1 * o, radius2=r2 * o, depth=.16 * o, location=(x, y, z * o), vertices=40)
        bitir(bpy.context.object, m, 0)


def tik(k, o, m="yesil", don=0):
    """Öne (x+) bakan onay işareti."""
    x, y, z = k
    boru((x, y - .3 * o, z), (x, y - .06 * o, z - .24 * o), .07 * o, m)
    boru((x, y - .06 * o, z - .24 * o), (x, y + .38 * o, z + .28 * o), .07 * o, m)


def pano(k=(0, 0, 1.5), g=2.1, y=2.8, satir=4, renk="mavi", isaret=True):
    cx, cy, cz = k
    kutu((cx - .08, cy, cz), (.14, g, y), renk, .1)
    kutu((cx, cy, cz - .06), (.05, g * .86, y * .84), "krem", .03)
    kutu((cx + .05, cy, cz + y * .47), (.16, g * .4, .24), "gri", .06)
    for i in range(satir):
        z = cz + y * .27 - i * y * .19
        if isaret:
            kutu((cx + .04, cy - g * .28, z), (.03, .3, .3), "acik", .03)
            tik((cx + .09, cy - g * .29, z + .03), .42)
        kutu((cx + .04, cy + g * .12, z), (.03, g * .42, .1), "gri", .03)


def istasyon():
    kutu((0, 0, -.06), (13, 9, .12), "acik", .06)
    kutu((0, -.4, .01), (13, 3.1, .03), "asfalt", 0)
    for x in range(-6, 7, 2):
        for y in (-1.8, 1.0):
            kutu((x, y, .035), (1.1, .1, .01), "sari", 0)
    # Bina: iki kanallı, önü açık
    kutu((-2.6, 3.0, 1.7), (5.4, 2.6, 3.4), "krem", .08)
    kutu((-2.6, 1.68, 2.0), (4.7, .06, 1.7), "cam", .03)
    for x in (-4.2, -2.6, -1.0):
        kutu((x, 1.64, 2.0), (.07, .05, 1.7), "krem", 0)
    kutu((-2.6, 0, 3.75), (5.8, 8.2, .42), "mavi", .1)
    kutu((-2.6, 0, 3.52), (5.7, 8.1, .08), "beyaz", .02)
    for x in (-5.1, -.1):
        for y in (-3.7, -2.3):
            kutu((x, y, 1.76), (.26, .26, 3.52), "gri", .05)
    kutu((.36, -.4, 3.75), (.08, 5.6, .72), "koyumavi", .05)
    yazi("ARAÇ MUAYENE", (.42, -.4, 3.75), .56, "krem", ON)
    # Fren test silindirleri ve far ölçer
    for x in (-3.6, -3.25):
        for y in (-1.15, .35):
            silindir((x, y, .06), .13, .95, "gri", "y")
    kutu((-.6, -2.5, .75), (.3, .5, 1.4), "sari", .06)
    kutu((-.44, -2.5, 1.12), (.03, .36, .4), "cam", .02)
    for x, y in ((2.3, 1.75), (3.9, 1.75), (5.5, 1.75), (2.3, -2.55), (5.5, -2.55)):
        koni(x, y, 1.15)
    for x, y in ((3.4, 3.3), (4.7, 3.6), (5.8, 3.0)):
        boru((x, y, 0), (x, y, .7), .07, "koyu")
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=4, radius=.62, location=(x, y, 1.15))
        bitir(bpy.context.object, "yesil", 0)


def tasi(f, k, aci=0, o=1.0):
    """f ile çizilen parçaları birlikte taşır, döndürür ve ölçekler."""
    once = set(bpy.data.objects)
    f()
    e = bpy.data.objects.new("e", None)
    bpy.context.collection.objects.link(e)
    for x in set(bpy.data.objects) - once - {e}:
        if x.parent is None:
            x.parent = e
    e.location, e.rotation_euler, e.scale = k, (0, 0, radians(aci)), (o, o, o)


def kahraman():
    istasyon()
    tasi(otomobil, (3.7, -.4, 0))
    tasi(lambda: otomobil("sari", True), (-2.9, -.4, .02))


def hazirlik():
    tasi(otomobil, (-1.2, -.5, 0), 12)
    tasi(lambda: pano((0, 0, 1.55), 1.9, 2.6), (.6, 1.75, 0), 4)


def kart(k, renk, foto=False, aci=0, o=1.0):
    def c():
        kutu((0, 0, 0), (.07, 2.3, 1.5), "krem", .08)
        kutu((.03, 0, .58), (.05, 2.3, .32), renk, .04)
        if foto:
            kutu((.05, -.68, -.12), (.03, .62, .78), "acik", .04)
            silindir((.08, -.68, .04), .15, .04, "koyumavi", "x")
            kutu((.08, -.68, -.3), (.04, .44, .26), "koyumavi", .1)
        for i, u in enumerate((1.05, .8, .95) if foto else (1.8, 1.5, 1.7)):
            kutu((.05, (-.22 if foto else -.95) + u / 2, .16 - i * .27), (.03, u, .1), "gri", .03)
    tasi(c, k, aci, o)


def belge():
    kart((0, .75, 1.75), "yesil", aci=-6, o=1.1)
    kart((.75, -.75, .95), "mavi", True, 6)
    halka((1.5, 1.35, .42), .3, .07, "gri", "z")
    kutu((1.5, 1.75, .42), (.4, .5, .2), "koyu", .1)
    boru((1.5, 1.95, .42), (1.5, 2.6, .42), .06, "gri")
    for y in (2.35, 2.55):
        boru((1.5, y, .42), (1.68, y, .42), .04, "gri")


def saat():
    silindir((0, 0, 1.6), 1.45, .3, "mavi", "x", .08, 96)
    silindir((.15, 0, 1.6), 1.22, .06, "krem", "x", .01, 96)
    for i in range(12):
        a = i * pi / 6
        kutu((.2, sin(a) * 1.02, 1.6 + cos(a) * 1.02), (.03, .07, .2 if i % 3 == 0 else .1), "koyu", .01, (-a, 0, 0))
    boru((.24, 0, 1.6), (.24, -.5, 1.95), .06, "koyu")
    boru((.27, 0, 1.6), (.27, 0, 2.5), .045, "koyu")
    silindir((.27, 0, 1.6), .1, .08, "sari", "x")
    for s in (-1, 1):
        boru((0, s * .8, .4), (.1, s * 1.05, .02), .1, "koyu")
        silindir((0, s * .85, 3.0), .36, .3, "sari", "x", .1)


def kontrol():
    kutu((0, 0, .02), (6.4, 3.4, .08), "asfalt", .04)
    for x in (-1.45, -1.1, 1.12, 1.47):
        silindir((x, 0, .1), .13, 2.4, "gri")
    tasi(otomobil, (0, 0, .16))
    kutu((2.7, 1.45, .8), (.3, .6, 1.5), "sari", .07)
    kutu((2.86, 1.45, 1.2), (.04, .42, .42), "cam", .02)
    boru((-1.6, 1.5, 0), (-1.6, 1.5, 2.2), .07, "koyu")
    kutu((-1.6, 1.5, 2.6), (.2, 1.6, 1.1), "koyu", .06)
    kutu((-1.48, 1.5, 2.6), (.04, 1.42, .92), "krem", .02)
    for i, h in enumerate((.3, .55, .42)):
        kutu((-1.44, 1.1 + i * .4, 2.28 + h / 2), (.03, .24, h), ("yesil", "sari", "mavi")[i], .01)


def sonuc():
    pano((0, 0, 1.6), 2.3, 3.0, 2, "yesil", False)
    silindir((.22, .75, .85), .72, .16, "yesil", "x", .05, 72)
    tik((.36, .72, .87), 1.0, "krem")


def para():
    for i in range(5):
        silindir((0, -.9, .1 + i * .19), .62, .16, "sari" if i % 2 else "turuncu", "z", .04, 72)
    for i in range(3):
        silindir((.5, .4, .1 + i * .19), .62, .16, "sari", "z", .04, 72)
    silindir((-.3, .85, 1.35), 1.0, .2, "sari", "x", .06, 96)
    halka_o = halka((-.18, .85, 1.35), .8, .04, "turuncu")
    halka_o.rotation_euler = (0, pi / 2, 0)
    yazi("₺", (-.17, .85, 1.35), 1.25, "koyu", ON)


def takvim():
    kutu((0, 0, 1.45), (.25, 2.7, 2.6), "krem", .1)
    kutu((.04, 0, 2.5), (.26, 2.72, .56), "mavi", .08)
    for y in (-.75, .75):
        boru((.05, y, 2.6), (.05, y, 3.02), .08, "koyu")
    for r in range(4):
        for c in range(5):
            sec = (r, c) == (2, 3)
            kutu((.14, -1.0 + c * .5, 1.92 - r * .45), (.06 if sec else .03, .36, .32), "sari" if sec else "acik", .04)
    tik((.24, .5, 1.05), .4, "koyumavi")


def uyari():
    profil_o = profil([(-1.5, 0), (0, 2.6), (1.5, 0)], -.12, .12, "kirmizi", .12)
    ic = profil([(-1.05, .27), (0, 2.08), (1.05, .27)], -.17, .17, "krem", .06)
    e = []
    for o in (profil_o, ic):
        o.rotation_euler = (0, 0, pi / 2)
        e.append(o)
    kutu((.2, 0, 1.12), (.08, .2, .8), "koyu", .06)
    silindir((.2, 0, .52), .13, .08, "koyu", "x")
    koni(.6, 1.75, 1.5)


KONU = dict(hazirlik=hazirlik, belge=belge, saat=saat, kontrol=kontrol, sonuc=sonuc, para=para, takvim=takvim, uyari=uyari)
ARAC = dict(otomobil=otomobil, ticari_otomobil=lambda: otomobil("sari", True), kamyonet=kamyonet, minibus=minibus, motosiklet=motosiklet,
            traktor=traktor, otobus=otobus, kamyon=kamyon, romork=romork)


def sahne(ad, f, en, boy, aci, yukseklik):
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    f()
    s = bpy.context.scene
    bpy.context.view_layer.update()
    d = bpy.context.evaluated_depsgraph_get()
    k = []
    for o in bpy.data.objects:
        if o.type in ("MESH", "FONT"):
            k += [o.matrix_world @ Vector(c) for c in o.bound_box]
    mn, mx = [min(c[i] for c in k) for i in range(3)], [max(c[i] for c in k) for i in range(3)]
    r = max(mx[i] - mn[i] for i in range(3))
    merkez = Vector([(a + b) / 2 for a, b in zip(mn, mx)])
    bpy.ops.mesh.primitive_plane_add(size=r * 12, location=(merkez.x, merkez.y, mn[2] - .002))
    bpy.context.object.is_shadow_catcher = True
    yon = Vector((cos(radians(aci)) * cos(radians(yukseklik)), sin(radians(aci)) * cos(radians(yukseklik)), sin(radians(yukseklik))))
    c = bpy.data.cameras.new("c")
    c.lens, c.clip_end = 70, 500
    ko = bpy.data.objects.new("c", c)
    s.collection.objects.link(ko)
    ko.rotation_euler = (-yon).to_track_quat("-Z", "Y").to_euler()
    ko.location = merkez + yon * r * 4
    s.camera = ko
    s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = en, boy, 100
    bpy.context.view_layer.update()
    yer, _ = ko.camera_fit_coords(d, [x for v in k for x in v])
    ko.location = yer + yon * r * .16
    for (x, y, z), g, b in (((.9, -1.1, 1.6), 1.0, 1.3), ((1.4, 1.3, .9), .35, 1.8), ((-1.3, .3, 1.5), .5, 1.5)):
        l = bpy.data.lights.new("l", "AREA")
        l.energy, l.size = g * 62 * r * r, b * r
        lo = bpy.data.objects.new("l", l)
        s.collection.objects.link(lo)
        lo.location = merkez + Vector((x, y, z)) * r * 1.3
        lo.rotation_euler = (merkez - lo.location).to_track_quat("-Z", "Y").to_euler()
    s.render.filepath = str(CIKTI / f"{ad}.webp")
    bpy.ops.render.render(write_still=True)


def ayarla():
    s = bpy.context.scene
    s.render.engine = "CYCLES"
    p = bpy.context.preferences.addons["cycles"].preferences
    for t in ("OPTIX", "CUDA"):
        try:
            p.compute_device_type = t
            p.get_devices()
            for d in p.devices:
                d.use = d.type == t
            s.cycles.device = "GPU"
            break
        except TypeError:
            continue
    s.cycles.samples, s.cycles.use_denoising = 96, True
    s.render.film_transparent = True
    s.view_settings.view_transform = "Standard"
    s.render.image_settings.file_format = "WEBP"
    s.render.image_settings.color_mode, s.render.image_settings.quality = "RGBA", 86
    s.world = s.world or bpy.data.worlds.new("w")
    s.world.use_nodes = True
    for n in s.world.node_tree.nodes:
        if n.type == "BACKGROUND":
            n.inputs[0].default_value, n.inputs[1].default_value = (.85, .92, 1, 1), .45


istenen = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
ayarla()
CIKTI.mkdir(parents=True, exist_ok=True)
for ad, f in ARAC.items():
    if not istenen or ad in istenen:
        sahne("arac-" + ad, f, 720, 480, -38, 18)
for ad, f in KONU.items():
    if not istenen or ad in istenen:
        sahne("konu-" + ad, f, 900, 680, -30, 16)
if not istenen or "kahraman" in istenen:
    sahne("kahraman", kahraman, 1800, 1200, -42, 20)
