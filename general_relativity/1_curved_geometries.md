Great circle - circle whose center == center of a sphere

prerequisites:
- compute surface area of a sphere
	- compute area of a circle

### compute area of a circle
[3blue1brown](https://www.3blue1brown.com/lessons/essence-of-calculus/)

![[Screenshot 2026-08-11 at 11.47.49.png|263]]
```bash
manimgl circle_area.py Test
```
We can divide a circle into concentric rings. 
$$area = \int_{0}^{R} 2\pi r\,dr = \frac{2\pi R^2}{2} = \pi R^2$$
### compute surface area of a sphere
Approach one: divide the sphere into vertical "lunes" pole to pole
Math gives correct result, but why is the area of a "lune" similar to that of rectangle?

Approach two: divide into circular strips
![[Screenshot 2026-08-11 at 14.14.41.png]]
```bash
manimgl sphere_surface.py SphereStrips
```
A strip is parametrized as angle $\theta$ and $d\theta$. For small enough $d\theta$, the surface is $circumference \cdot slanted\_width$, where $slanted\_width = Rsin\, d \theta$. 
So we get:
$$ Area = 2\int_{0}^{\pi/2} 2\pi R cos\theta \,Rsin\,d\theta$$
To avoid messing with negative angles, we just take integral from 0 to $\pi/2$ twice. We also just use $sin\,d\theta = d\theta$ for infinitesimal angle:
$$Area = 4\pi R^2 \int_0^{\pi/2}cos\theta d\theta = \left. 4\pi R^2 sin\theta\right
|_0^{\pi/2} = 4\pi R^2 (1 - 0) = 4 \pi R^2$$

### Sum of interior angles of a triangle on spherical surface
$\sum interior\_angles = \pi + \frac{A}{a^2}$ , where $a$ is the radius of the sphere and $A$ is square of the triangle. 
Particular case #1: for a triangle occupying full quarter-segment of upper hemisphere:
$$A = \frac{1}{8}4\pi a^2 = \frac{\pi a^2}{2}$$
$$ \sum interior\_angles = \pi + \frac{\pi}{2} = \frac{3}{2}\pi$$
Which matches with this triangle having three right angles.

General case.
a) a ***Lune*** is an area between two lines. Line on a circle is always a ***great circle***. Two lines will always intersect at opposite poles.
The area of a lune is given by $A = 2 \pi a^2 \theta$. This is easily provable from max angle being $2\pi$ and known area of a sphere.
![[Screenshot 2026-08-12 at 10.18.17.png|471]]
```bash
manimgl sphere_surface.py RightSphericalTriangle
```
Next, imagine an arbitrary triangle. Every angle of a triangle corresponds to some lune. The opposite of that angle also corresponds to the same, equal lune. 
In total there are 6 lunes, 1 direct and 1 opposite corresponding to each of 3 of the angles. Altogether, they have the following properties:
- they cover the entire sphere
- they intersect exactly over our triangle $T$, and they create a similar triangle $T'$ on the opposite side of the sphere
- they cover the triangles $T$ and $T'$ 3 times each
This means that their sum of areas *overcount* the area of the triangle 4 times:
$$A_{lunes} = A_{sphere} + 4A_{triangle}$$
$$4a^2(\alpha + \beta + \gamma) = 4\pi a^2 + 4A$$
$$\alpha + \beta + \gamma = \pi + \frac{A}{a^2}$$
