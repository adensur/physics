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

        def label(tex, anchor, color=WHITE, scale=0.75, nudge=ORIGIN):
            """Upright screen-space label that tracks the projection of a 3d point.

            The updater is what keeps it attached while you orbit the camera;
            without it the label would stay frozen where the initial view put it.
            """
            mob = Tex(tex).set_color(color).scale(scale).fix_in_frame()

            # closure, not default args: manimlib inspects the arity and would
            # pass dt into a second positional parameter
            target = np.array(anchor)

            def pin(m):
                m.move_to(self.frame.to_fixed_frame_point(target) + nudge)

            pin(mob)
            mob.add_updater(pin)
            self.add(mob)
            return mob

        # --- the sphere ---
        sphere = Sphere(radius=RADIUS, resolution=(64, 32))
        sphere.set_color(BLUE_E, opacity=0.30)
        sphere.set_shading(0.2, 0.2, 0.3)
        mesh = SurfaceMesh(sphere, resolution=(25, 13))
        mesh.set_stroke(BLUE_B, width=0.8, opacity=0.18)
        self.add(sphere, mesh)

        # polar axis + equator, so latitude has something to be measured from
        axis = DashedLine(RADIUS * 1.2 * IN, RADIUS * 1.2 * OUT)
        axis.set_stroke(GREY_B, width=1.5, opacity=0.6)
        equator = ParametricCurve(lambda t: lat_point(0, t), t_range=(0, TAU, 0.02))
        equator.set_stroke(GREY_B, width=2, opacity=0.45)
        # set_depth_test=False -> drawn over the solid sphere instead of clipped by it
        self.add(axis, equator, set_depth_test=False)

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
