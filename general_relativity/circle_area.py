import numpy as np

from manimlib import *

class Test(Scene):
    def construct(self):
        R = 2.8              # radius of the whole disk
        n_strips = 10        # how many strips we chop it into
        highlight = 7        # which strip gets called out
        t = R / n_strips     # strip pitch
        gap = 0.14 * t       # sliver of background between strips

        strips = VGroup()
        for i in range(n_strips):
            inner = i * t
            outer = (i + 1) * t - gap
            if i == highlight:
                color, opacity = YELLOW, 1.0
                r_inner, r_outer = inner, outer
            else:
                # dark in the middle -> light at the rim, so the disk reads as one object
                color = interpolate_color(BLUE_E, BLUE_B, i / (n_strips - 1))
                opacity = 0.9
            strips.add(Annulus(
                inner_radius=inner,
                outer_radius=outer,
                fill_color=color,
                fill_opacity=opacity,
                stroke_width=0,
            ))
        self.add(strips)

        # faint rim to give the disk a defined edge
        self.add(Circle(radius=R, stroke_color=BLUE_B, stroke_width=1.5, stroke_opacity=0.5))

        # --- r: radius out to the inner edge of the highlighted strip ---
        radius_line = Line(ORIGIN, r_inner * RIGHT, stroke_color=WHITE, stroke_width=3)
        center_dot = Dot(ORIGIN, radius=0.05, fill_color=WHITE)
        r_label = Tex("r").set_color(WHITE).scale(0.9)
        r_label.next_to(radius_line, UP, buff=0.12)
        self.add(radius_line, center_dot, r_label)

        # --- dr: strip is too thin to label in place, so use a leader ---
        angle = 62 * DEGREES
        direction = np.array([np.cos(angle), np.sin(angle), 0])
        strip_mid = 0.5 * (r_inner + r_outer) * direction
        leader = Arrow(
            strip_mid + 1.3 * direction, strip_mid,
            buff=0, fill_color=YELLOW, thickness=4,
        )
        dr_label = Tex("dr").set_color(YELLOW).scale(0.9)
        dr_label.next_to(leader.get_start(), direction, buff=0.12)
        self.add(leader, dr_label)

        self.wait()
