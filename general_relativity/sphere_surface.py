from manimlib import *
import numpy as np


RADIUS = 2.5


def lat_point(lat, phi, radius=RADIUS):
    """Point on a sphere, with `lat` measured up from the equator (as in the notes)."""
    return radius * np.array([
        np.cos(lat) * np.cos(phi),
        np.cos(lat) * np.sin(phi),
        np.sin(lat),
    ])


def unit(v):
    return np.array(v) / np.linalg.norm(v)


def slerp(p, q, t):
    """Walk the great circle from p to q. Both must sit at the same radius."""
    p, q = np.array(p), np.array(q)
    omega = np.arccos(np.clip(np.dot(unit(p), unit(q)), -1, 1))
    if omega < 1e-9:
        return p
    return (np.sin((1 - t) * omega) * p + np.sin(t * omega) * q) / np.sin(omega)


def geodesic(p, q, scale=1.0):
    """The great-circle arc joining two points on the sphere."""
    return ParametricCurve(lambda t: slerp(p, q, t) * scale, t_range=(0, 1, 0.01))


def tangent(vertex, toward):
    """Unit tangent at `vertex`, pointing along the great circle toward `toward`."""
    v = unit(vertex)
    d = np.array(toward) - np.dot(toward, v) * v
    return unit(d)


def interior_angle(vertex, p, q):
    """Angle of the spherical triangle at `vertex`, between the sides to p and q."""
    t1, t2 = tangent(vertex, p), tangent(vertex, q)
    return np.arccos(np.clip(np.dot(t1, t2), -1, 1))


def angle_arc(vertex, p, q, rho=0.17, scale=1.012):
    """Small arc on the surface marking the interior angle at `vertex`."""
    r = np.linalg.norm(vertex)
    v = unit(vertex)
    e1 = tangent(vertex, p)
    t2 = tangent(vertex, q)
    ang = np.arccos(np.clip(np.dot(e1, t2), -1, 1))
    e2 = unit(t2 - np.dot(t2, e1) * e1)

    def f(s):
        direction = np.cos(s * ang) * e1 + np.sin(s * ang) * e2
        return r * scale * (np.cos(rho) * v + np.sin(rho) * direction)

    return ParametricCurve(f, t_range=(0, 1, 0.02))


def angle_label_anchor(vertex, p, q, rho=0.34, scale=1.02):
    """A point just outside the angle arc, on its bisector, to hang a label on."""
    r = np.linalg.norm(vertex)
    v = unit(vertex)
    bisector = unit(tangent(vertex, p) + tangent(vertex, q))
    return r * scale * (np.cos(rho) * v + np.sin(rho) * bisector)


def right_angle_marker(vertex, p, q, rho=0.14, scale=1.012):
    """The little square, drawn on the surface rather than flat."""
    r = np.linalg.norm(vertex)
    v = unit(vertex)
    e1, e2 = tangent(vertex, p), tangent(vertex, q)

    def on_sphere(direction, radius):
        return r * scale * (np.cos(radius) * v + np.sin(radius) * direction)

    corner = on_sphere(unit(e1 + e2), rho * np.sqrt(2))
    return VMobject().set_points_as_corners([
        on_sphere(e1, rho), corner, on_sphere(e2, rho),
    ])


def spherical_triangle(a, b, c, scale=1.004, resolution=(48, 48)):
    """The geodesic patch bounded by the three great-circle arcs.

    Swept by walking the arc from b to c and joining every point of it back to a.
    """
    return ParametricSurface(
        lambda u, v: slerp(a, slerp(b, c, v), u) * scale,
        u_range=(0, 1),
        v_range=(0, 1),
        resolution=resolution,
    )


def great_circle(p, q, scale=1.0):
    """The full great circle through two points, not just the arc between them."""
    a = unit(p)
    n = unit(np.cross(p, q))
    b = np.cross(n, a)
    r = np.linalg.norm(p)
    return ParametricCurve(
        lambda t: r * scale * (np.cos(t) * a + np.sin(t) * b),
        t_range=(0, TAU, 0.02),
    )


def lune(vertex, p, q, antipodal=False, scale=1.006, resolution=(24, 48)):
    """The wedge between the two great circles meeting at `vertex`.

    Runs pole to pole (vertex to its antipode) and spans the interior angle, so
    it is exactly the lune that contains the triangle. `antipodal` gives the
    vertically-opposite lune, the point reflection of this one.
    """
    r = np.linalg.norm(vertex)
    v = unit(vertex)
    e1 = tangent(vertex, p)
    t2 = tangent(vertex, q)
    ang = np.arccos(np.clip(np.dot(e1, t2), -1, 1))
    e2 = unit(t2 - np.dot(t2, e1) * e1)

    def f(u, s):
        direction = np.cos(u * ang) * e1 + np.sin(u * ang) * e2
        point = np.cos(s) * v + np.sin(s) * direction
        return r * scale * (-point if antipodal else point)

    return ParametricSurface(
        f, u_range=(0, 1), v_range=(0, PI), resolution=resolution
    )


def add_globe(scene, opacity=0.30):
    """Translucent sphere + wireframe + polar axis + equator."""
    sphere = Sphere(radius=RADIUS, resolution=(64, 32))
    sphere.set_color(BLUE_E, opacity=opacity)
    sphere.set_shading(0.2, 0.2, 0.3)
    mesh = SurfaceMesh(sphere, resolution=(25, 13))
    mesh.set_stroke(BLUE_B, width=0.8, opacity=0.18)
    scene.add(sphere, mesh)

    axis = DashedLine(RADIUS * 1.2 * IN, RADIUS * 1.2 * OUT)
    axis.set_stroke(GREY_B, width=1.5, opacity=0.6)
    equator = ParametricCurve(lambda t: lat_point(0, t), t_range=(0, TAU, 0.02))
    equator.set_stroke(GREY_B, width=2, opacity=0.45)
    # set_depth_test=False -> drawn over the solid sphere instead of clipped by it
    scene.add(axis, equator, set_depth_test=False)
    return sphere, mesh


def pinned_label(scene, tex, anchor, color=WHITE, scale=0.75, nudge=ORIGIN,
                 hide_when_behind=False):
    """Upright screen-space label that tracks the projection of a 3d point.

    The updater is what keeps it attached while you orbit the camera; without it
    the label would stay frozen where the initial view happened to put it. Being
    fixed in frame it also draws over the sphere, so `hide_when_behind` fades it
    out once its anchor rotates onto the far side.
    """
    mob = Tex(tex).set_color(color).scale(scale).fix_in_frame()

    # closure, not default args: manimlib inspects the arity and would pass dt
    # into a second positional parameter
    target = np.array(anchor)

    def pin(m):
        m.move_to(scene.frame.to_fixed_frame_point(target) + nudge)
        if hide_when_behind:
            facing = np.dot(unit(target),
                            unit(scene.frame.get_implied_camera_location()))
            m.set_opacity(float(np.clip((facing - 0.02) / 0.12, 0, 1)))

    pin(mob)
    mob.add_updater(pin)
    scene.add(mob)
    return mob


class SphereStrips(ThreeDScene):
    """Approach two: the sphere as a stack of circular strips of latitude."""

    def construct(self):
        theta = 35 * DEG
        d_theta = 13 * DEG          # exaggerated; a real dtheta would be invisible
        cam_phi = -120 * DEG        # longitude facing the camera in the default view
        # Radial callouts only read well near the limbs, where "outward" still has
        # some extent on screen, so each one gets its own longitude. These are
        # tuned for the default view; orbit far enough and they will foreshorten.
        phi_ang = cam_phi + 65 * DEG    # R / theta / dtheta, screen right
        phi_slant = cam_phi - 45 * DEG  # R dtheta, front left
        phi_chord = cam_phi - 95 * DEG  # R cos(theta), screen left

        self.frame.set_euler_angles(theta=-30 * DEG, phi=68 * DEG)
        add_globe(self)

        def label(tex, anchor, **kw):
            return pinned_label(self, tex, anchor, **kw)

        # --- the strip ---
        strip = ParametricSurface(
            lambda lat, phi: lat_point(lat, phi, RADIUS * 1.004),
            u_range=(theta, theta + d_theta),
            v_range=(0, TAU),
            resolution=(8, 64),
        )
        strip.set_color(YELLOW, opacity=0.95)
        strip.set_shading(0.15, 0.2, 0.0)
        self.add(strip)

        # --- R, theta, dtheta: the central angle the strip subtends ---
        for lat in (theta, theta + d_theta):
            ray = Line(ORIGIN, lat_point(lat, phi_ang, RADIUS * 1.28))
            ray.set_stroke(WHITE, width=2, opacity=0.9)
            self.add(ray, set_depth_test=False)

        eq_ray = Line(ORIGIN, lat_point(0, phi_ang, RADIUS))
        eq_ray.set_stroke(GREY_B, width=2, opacity=0.7)
        self.add(eq_ray, set_depth_test=False)

        theta_arc = ParametricCurve(
            lambda t: lat_point(t, phi_ang, RADIUS * 0.42), t_range=(0, theta, 0.01)
        )
        theta_arc.set_stroke(WHITE, width=2.5)
        self.add(theta_arc, set_depth_test=False)
        label(R"\theta", lat_point(theta / 2, phi_ang, RADIUS * 0.55),
              nudge=0.15 * RIGHT)

        d_theta_arc = ParametricCurve(
            lambda t: lat_point(t, phi_ang, RADIUS * 1.28),
            t_range=(theta, theta + d_theta, 0.01),
        )
        d_theta_arc.set_stroke(WHITE, width=3)
        self.add(d_theta_arc, set_depth_test=False)
        label(R"d\theta", lat_point(theta + d_theta / 2, phi_ang, RADIUS * 1.42),
              scale=0.7, nudge=0.3 * RIGHT)

        label("R", lat_point(theta, phi_ang, RADIUS * 0.32),
              nudge=0.3 * UP + 0.1 * LEFT)

        # --- circumference: the strip's own circle has radius R cos(theta) ---
        strip_circle = ParametricCurve(
            lambda t: lat_point(theta, t, RADIUS * 1.01), t_range=(0, TAU, 0.02)
        )
        strip_circle.set_stroke(ORANGE, width=4)
        self.add(strip_circle)

        axis_foot = RADIUS * np.sin(theta) * OUT
        chord = Line(axis_foot, lat_point(theta, phi_chord))
        chord.set_stroke(ORANGE, width=2.5)
        self.add(chord, set_depth_test=False)
        label(R"R\cos\theta", chord.get_center(), color=ORANGE, scale=0.6,
              nudge=0.85 * DOWN)

        # --- slanted width: R d(theta) ---
        slant = ParametricCurve(
            lambda t: lat_point(t, phi_slant, RADIUS * 1.015),
            t_range=(theta, theta + d_theta, 0.005),
        )
        slant.set_stroke(RED, width=7)
        self.add(slant)
        leader_tip = lat_point(theta + d_theta / 2, phi_slant, RADIUS * 1.38)
        leader = Line(
            lat_point(theta + d_theta / 2, phi_slant, RADIUS * 1.03), leader_tip
        )
        leader.set_stroke(RED, width=2)
        self.add(leader)
        label(R"R\,d\theta", leader_tip, color=RED, scale=0.6, nudge=0.28 * UP)

        # --- the takeaway ---
        formula = Tex(
            R"dA = \underbrace{2\pi R\cos\theta}_{\text{circumference}}"
            R"\cdot \underbrace{R\,d\theta}_{\text{width}}",
            t2c={R"2\pi R\cos\theta": ORANGE, R"R\,d\theta": RED},
        )
        formula.scale(0.8).fix_in_frame().to_corner(DL)
        self.add(formula)

        self.wait()


class RightSphericalTriangle(ThreeDScene):
    """A spherical triangle with one right angle, for the angle-excess formula.

    One side runs along the equator, one runs up a meridian toward the pole, and
    they meet at the right angle. Push `apex_lat` to 90 degrees and the apex
    lands on the pole itself, which turns the second angle into a right angle
    too and makes the triangle an eighth-of-a-sphere style wedge.
    """

    apex_lat = 55 * DEG   # how far up the meridian the third vertex sits
    base_lon = 65 * DEG   # how far along the equator the base runs

    def construct(self):
        # vertex_r: right angle, where the equator meets the meridian
        # vertex_e: the far end of the equatorial side
        # vertex_p: up the meridian, toward the pole
        vertex_r = lat_point(0, 0)
        vertex_e = lat_point(0, self.base_lon)
        vertex_p = lat_point(self.apex_lat, 0)

        # look at the middle of the triangle, from a bit above the equator
        cam_phi = self.base_lon / 2
        self.frame.set_euler_angles(theta=cam_phi + 90 * DEG, phi=62 * DEG)
        add_globe(self)

        # the meridian carries on past the apex to the pole, to show where it aims
        pole = RADIUS * OUT
        if self.apex_lat < 89.5 * DEG:   # degenerate once the apex *is* the pole
            to_pole = DashedVMobject(
                geodesic(vertex_p, pole, scale=1.004), num_dashes=14
            )
            to_pole.set_stroke(GREY_B, width=2.5, opacity=0.7)
            self.add(to_pole)
        self.add(Dot(pole * 1.004, radius=0.045, fill_color=GREY_B))

        # --- the triangle ---
        patch = spherical_triangle(vertex_r, vertex_e, vertex_p)
        patch.set_color(RED_E, opacity=0.85)
        patch.set_shading(0.15, 0.2, 0.0)
        self.add(patch)

        for p, q in [(vertex_r, vertex_e), (vertex_e, vertex_p), (vertex_p, vertex_r)]:
            side = geodesic(p, q, scale=1.012)
            side.set_stroke(YELLOW, width=4)
            self.add(side)

        for v in (vertex_r, vertex_e, vertex_p):
            self.add(Dot(v * 1.014, radius=0.04, fill_color=YELLOW))

        # --- the three interior angles ---
        # the right angle gets a square instead of an arc
        square = right_angle_marker(vertex_r, vertex_e, vertex_p)
        square.set_stroke(WHITE, width=3)
        self.add(square)
        pinned_label(
            self, R"\tfrac{\pi}{2}",
            angle_label_anchor(vertex_r, vertex_e, vertex_p, rho=0.32),
            scale=0.6, nudge=0.1 * DOWN,
        )

        for vertex, p, q, tex, nudge in [
            (vertex_e, vertex_r, vertex_p, R"\beta", 0.12 * RIGHT),
            (vertex_p, vertex_e, vertex_r, R"\gamma", 0.15 * UP),
        ]:
            arc = angle_arc(vertex, p, q)
            arc.set_stroke(WHITE, width=3)
            self.add(arc)
            pinned_label(self, tex, angle_label_anchor(vertex, p, q),
                         scale=0.7, nudge=nudge)

        # --- the area ---
        centroid = RADIUS * 1.02 * unit(vertex_r + vertex_e + vertex_p)
        pinned_label(self, "A", centroid, scale=0.9)

        # --- the claim, specialised to this triangle ---
        formula = Tex(
            R"\tfrac{\pi}{2} + \beta + \gamma = \pi + \frac{A}{a^2}",
            t2c={"A": WHITE},
        )
        formula.scale(0.85).fix_in_frame().to_corner(DL)
        self.add(formula)

        self.wait()


class LuneProof(ThreeDScene):
    """Girard's theorem: three great circles, six lunes, one triple-counted triangle.

    Nothing here uses the right angle from RightSphericalTriangle -- the argument
    is the same for any spherical triangle, so this one is deliberately generic.
    """

    # (lat, lon) of the three vertices
    vertices = [(12 * DEG, -38 * DEG), (6 * DEG, 42 * DEG), (58 * DEG, 2 * DEG)]

    # Radii, smallest first, so each layer draws on top of the previous one.
    # Stacking three translucent lunes over the fill just washes it out, so the
    # triangle stays on top and instead pulses to each lune's colour in turn.
    R_LUNES = (1.006, 1.009, 1.012)   # staggered to keep them out of z-fighting
    R_FILL, R_CIRCLE, R_ARC, R_SIDE = 1.020, 1.026, 1.030, 1.032

    def construct(self):
        v = [lat_point(lat, lon) for lat, lon in self.vertices]
        colors = [GREEN_C, PURPLE_B, GOLD_C]
        names = [R"\alpha", R"\beta", R"\gamma"]

        self.frame.set_euler_angles(theta=90 * DEG, phi=62 * DEG)
        add_globe(self)

        # --- the triangle ---
        tri = spherical_triangle(v[0], v[1], v[2], scale=self.R_FILL)
        tri.set_color(RED_E, opacity=0.9)
        tri.set_shading(0.15, 0.2, 0.0)
        sides = VGroup(*[
            geodesic(v[i], v[(i + 1) % 3], scale=self.R_SIDE) for i in range(3)
        ])
        sides.set_stroke(WHITE, width=4)
        self.play(FadeIn(tri), ShowCreation(sides, lag_ratio=0.3), run_time=2)

        # the antipodal copy, congruent and equal in area, waiting on the far side
        anti_tri = spherical_triangle(-v[0], -v[1], -v[2], scale=self.R_FILL)
        anti_tri.set_color(RED_E, opacity=0.9)
        anti_tri.set_shading(0.15, 0.2, 0.0)
        anti_sides = VGroup(*[
            geodesic(-v[i], -v[(i + 1) % 3], scale=self.R_SIDE) for i in range(3)
        ])
        anti_sides.set_stroke(WHITE, width=4)
        self.add(anti_tri, anti_sides)

        centroid = unit(v[0] + v[1] + v[2]) * RADIUS
        pinned_label(self, "T", centroid * self.R_ARC, scale=0.9,
                     hide_when_behind=True)
        pinned_label(self, "T'", -centroid * self.R_ARC, scale=0.9,
                     hide_when_behind=True)

        # --- the three interior angles ---
        arcs, angle_labels = VGroup(), []
        for i in range(3):
            p, q = v[(i + 1) % 3], v[(i + 2) % 3]
            arc = angle_arc(v[i], p, q, scale=self.R_ARC)
            arc.set_stroke(colors[i], width=4)
            arcs.add(arc)
            angle_labels.append(pinned_label(
                self, names[i], angle_label_anchor(v[i], p, q, scale=self.R_ARC),
                color=colors[i], scale=0.8, hide_when_behind=True,
            ))
        self.play(ShowCreation(arcs), run_time=1.5)

        # --- extend every side to a full great circle ---
        circles = VGroup(*[
            great_circle(v[i], v[(i + 1) % 3], scale=self.R_CIRCLE)
            for i in range(3)
        ])
        circles.set_stroke(WHITE, width=2, opacity=0.55)
        self.play(ShowCreation(circles, lag_ratio=0.4), run_time=3)
        self.wait(0.5)

        # --- each vertex angle opens a lune, and each lune swallows the triangle ---
        text = VGroup(
            Tex(R"\text{lune of angle } \theta \;\longrightarrow\; 2\theta a^2"),
            Tex(R"\text{6 lunes cover the sphere,}"),
            Tex(R"\text{counting } T \text{ and } T' \text{ three times each}"),
            Tex(R"4a^2(\alpha + \beta + \gamma) = 4\pi a^2 + 4A",
                t2c={R"\alpha": colors[0], R"\beta": colors[1], R"\gamma": colors[2]}),
            Tex(R"\alpha + \beta + \gamma = \pi + \frac{A}{a^2}",
                t2c={R"\alpha": colors[0], R"\beta": colors[1], R"\gamma": colors[2]}),
        )
        for line in text:
            line.scale(0.62)
        text.arrange(DOWN, aligned_edge=LEFT, buff=0.22)
        text.fix_in_frame().to_corner(DL)
        for line in text:
            line.set_opacity(0)

        self.play(text[0].animate.set_opacity(1))

        lunes, anti_lunes = [], []
        for i in range(3):
            p, q = v[(i + 1) % 3], v[(i + 2) % 3]
            wedge = lune(v[i], p, q, scale=self.R_LUNES[i])
            wedge.set_color(colors[i], opacity=0.55)
            wedge.set_shading(0.1, 0.1, 0.0)
            twin = lune(v[i], p, q, antipodal=True, scale=self.R_LUNES[i])
            twin.set_color(colors[i], opacity=0.55)
            twin.set_shading(0.1, 0.1, 0.0)
            lunes.append(wedge)
            anti_lunes.append(twin)

            # pulsing T to the lune's colour is the "and this one contains T too"
            # beat; three pulses is the whole of the triple count
            self.play(
                FadeIn(wedge), FadeIn(twin),
                tri.animate.set_color(colors[i], opacity=0.9),
                run_time=1.2,
            )
            self.wait(0.5)
            self.play(
                tri.animate.set_color(RED_E, opacity=0.9),
                wedge.animate.set_opacity(0.42),
                twin.animate.set_opacity(0.42),
                run_time=0.6,
            )

        self.wait(0.5)
        self.play(text[1].animate.set_opacity(1),
                  text[2].animate.set_opacity(1))

        # --- orbit round the back: the far side is tiled by the antipodal three ---
        # the angle labels hide themselves on the way round, so nothing to fade
        # tilt as well as spin: T' sits in the southern hemisphere, so ending on
        # azimuth alone would leave it clipped against the bottom of the frame
        def orbit(f, dt):
            f.increment_theta(0.55 * dt)
            f.increment_phi(0.14 * dt)

        self.frame.add_updater(orbit)
        self.wait(6)
        self.frame.clear_updaters()
        self.wait(0.5)

        # --- the count ---
        self.play(text[3].animate.set_opacity(1))
        self.wait(1)
        self.play(text[4].animate.set_opacity(1))
        self.wait(2)
