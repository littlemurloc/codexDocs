"""Exec after the Part and tile definitions. Only meadow is added to the caller."""


def meadow(key, n, packed):
    part = p
    rand = random.Random(91027 if key.endswith('N') else 91033)
    draw = rand.uniform
    wind = []
    for j in range(n):
        x = -60 + j * 120 / (n - 1)

        def gust(t, x=x):
            w = .29*sin(4*t-.096*x) + .125*sin(6*t-.16*x) + .075*sin(2*t-.054*x)
            return (w, .065*cos(4*t-.096*x), -.24*w*w)

        wind.append(part.bone('Grass%02d' % j, (x, part.pos.y, 0), gust))

    # The original tufts follow the terrain, including the clipped river edge.
    # Sample only blade feet. Neither the old seed caps nor rocks are anchors.
    anchors = []
    low, high = [1e6]*3, [-1e6]*3
    start = len(part.f)

    def collect(f, pts, uv, material):
        u0, v0 = uv[0]
        cell = int(u0*8) + 8*int(v0*8)
        if not (19 <= cell <= 27 and len(pts) == 3):
            return (tile(uv) if packed else uv), [{root: 1}]*len(pts)
        for pt in pts:
            for k in range(3):
                low[k] = min(low[k], pt[k])
                high[k] = max(high[k], pt[k])
        a, b, tip = pts
        if abs(a.z-b.z) < .00002 and tip.z > a.z:
            foot = (a+b)*.5
            x, y = foot.xy
            size = min(1.87, .27 + .80*(tip.z-foot.z))
            # Irregular drifts along the banks, interrupted by open ground.
            patch = sin(.45*x+.63*y) + .62*cos(.81*x-.4*y) + .45*sin(1.7*y)
            priority = rand.random() + .145*patch + .17*size
            anchors.append((priority, foot, size))

    part.copy(key, collect)
    rocks = sum(len(f)-2 for f in part.f[start:])
    # FBX triangulates the ribbon quads, so also cap post-export loops.
    limit = min(10800, 32000 // 3)
    budget = limit - rocks
    loops = 32000 - sum(map(len, part.f[start:]))
    clusters = blades = ears = 0
    grid = {}

    # Keep the narrow leaves readable from the battlefield camera. Width
    # rotates along the blade, with lengthwise grain inside a single swatch.
    def ribbon(rows, colors):
        for i, ((a, r, wa), (b, s, wb)) in enumerate(zip(rows, rows[1:])):
            c = colors[i]
            x, y = c % 8 + .5, c // 8 + .5
            v = y - .32 + .64*i/(len(rows)-1)
            end = v + .64/(len(rows)-1)
            pts = [a-r, a+r, b+s, b-s]
            tex = [(x-.17, v), (x+.17, v), (x+.17, end), (x-.17, end)]
            weights = [wa, wa, wb, wb]
            if not s.length_squared:
                pts.pop()
                weights.pop()
                tex[2:] = [(x, end)]
            uv = [(u/8, v/8) for u, v in tex]
            faces.append((pts, tile(uv) if packed else uv, weights))

    for _, foot, size in sorted(anchors, key=lambda a: -a[0]):
        if budget < 16 or loops < 36:
            break
        x, y = foot.xy
        ix, iy = int(x // 1), int(y // 1)
        radius = .26 + .205*size
        if any((x-a)**2+(y-b)**2 < (radius+r)**2
               for i in range(ix-2, ix+3) for j in range(iy-2, iy+3)
               for a, b, r in grid.get((i, j), ())):
            continue
        mix = line(wind, (x+60)/120)

        def weight(t):
            w = sat(t)
            if w <= .00001:
                return {root: 1}
            if w >= .99999:
                return mix
            return {root: 1-w, **{bone: w*k for bone, k in mix.items()}}

        faces = []
        ripeness = sin(.32*x-.55*y) + .65*cos(.74*x+.31*y) + draw(-.54, .54)
        # Moss, olive, weathered straw, russet. Pale tips are reserved for ears.
        tones = ((19, 20, 20, 21, 57) if ripeness < -.55 else
                 (20, 21, 21, 22, 57, 14) if ripeness < .65 else
                 (21, 22, 23, 14, 6, 58))
        count = 4 + int(size > 1 and rand.random() < .55)
        seeded = size > .92 and rand.random() < .36 + .105*ripeness
        angle = draw(0, tau)
        lean = .23 + .10*sin(x*.39+y*.51)
        for j in range(count):
            a = angle + j*2.39996 + draw(-.21, .21)
            dx, dy = cos(a), sin(a)
            outer = j >= 3
            h = size * (draw(.47, .74) if outer else draw(.79, 1.12))
            reach = draw(.68, .91) if outer else draw(.29, .64)
            fall = draw(.36, .46) if outer else draw(.12, .30)
            width = h*draw(.039, .062)
            twist = draw(-.43, .43)
            base = foot + V((dx, dy, 0))*(.075*size)
            shade = rand.choice(tones)
            tip = rand.choice((shade, shade, 22, 14, 23)) if not outer else shade
            rows = []
            profile = ((0, .66), (.53, .93), (1, 0)) if outer else (
                (0, .65), (.33, 1), (.67, .61), (1, 0))
            for t, breadth in profile:
                sweep = t*(.21+.79*t)
                q = base + h*V(((lean + reach*dx)*sweep, .69*reach*dy*sweep,
                                t*(1+fall)-fall*t**3))
                side = V((1, -.36*dx + twist*t, 0)).normalized()*(width*breadth)
                rows.append((q, side, weight(.49*h*t**1.68)))
            ribbon(rows, [shade, tip] if outer else [rand.choice((20, 57, shade)), shade, tip])

        if seeded:
            # Slender culm flowing directly into a nodding, two-tone oat panicle.
            h = size*draw(1.02, 1.24)
            bow, drift = draw(.14, .33), draw(-.17, .17)
            rows = []
            for t, breadth in ((0, .017), (.44, .013), (.78, .009), (1, .008)):
                q = foot + h*V((bow*t*t, drift*t, t))
                rows.append((q, V((breadth*h, 0, 0)), weight(.52*h*t**1.65)))
            ribbon(rows, [57, 21, 23])
            top, side, wt = rows[-1]
            plume = [(top, side, wt)]
            for t, width in ((.29, .036), (.68, .026), (1, 0)):
                q = top + h*V((.15*t+.095*t*t, drift*.29*t, .32*t-.123*t*t))
                plume.append((q, V((.62, .18, -.78))*(h*width), wt))
            ribbon(plume, [14, rand.choice((15, 23, 59)), rand.choice((15, 24, 59))])

        cost = sum(len(q)-2 for q, _, _ in faces)
        corners = cost + 2*len(faces)
        if cost > budget or corners > loops:
            continue
        # Reject an entire tuft at the source boundary, leaving the arc intact.
        if any(not (low[0]+.49 <= q.x <= high[0]-.49 and
                    low[1]+.065 <= q.y <= high[1]-.065 and
                    q.z <= high[2]) for pts, _, _ in faces for q in pts):
            continue
        grid.setdefault((ix, iy), []).append((x, y, radius))
        for pts, uv, weights in faces:
            part.poly(pts, uv, weights, True)
        budget -= cost
        loops -= corners
        clusters += 1
        blades += count
        ears += seeded
    print(key, 'clusters', clusters, 'blades', blades, 'ears', ears, 'rocks', rocks,
          'tris', limit-budget, 'loops', 32000-loops, flush=True)
