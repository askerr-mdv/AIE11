// Decorative turbofan drawing. The canvas is a fixed-size illustration scaled by CSS.
function blueprint() {
  const c = document.getElementById("art").getContext("2d");
  if (!c) return;
  const tau = 2 * Math.PI,
    pi = Math.PI;
  c.scale(3, 3);
  c.lineCap = "round";
  c.lineJoin = "round";
  const ink = "#9ce2ff",
    base = "#0d3159",
    pale = "#69b9ff",
    bright = "#c4edff";
  function stroke(w, col, a) {
    c.lineWidth = w;
    c.strokeStyle = col;
    c.globalAlpha = a;
    c.stroke();
    c.globalAlpha = 1;
  }
  function path(pts, w = 0.65, a = 0.7, col = ink, fill = "") {
    c.beginPath();
    for (let [x, y] of pts) c.lineTo(x, y);
    if (fill) {
      c.closePath();
      c.fillStyle = fill;
      c.fill();
    }
    stroke(w, col, a);
  }
  function oval(x, y, r, h = r, w = 0.64, a = 0.7, col = ink, fill = "") {
    c.beginPath();
    c.ellipse(x, y, r, h, 0, 0, tau);
    if (fill) {
      c.fillStyle = fill;
      c.fill();
    }
    stroke(w, col, a);
  }
  function ticks(x, y) {
    path(
      [
        [x - 5, y],
        [x + 5, y],
      ],
      0.65,
      0.7,
    );
    path(
      [
        [x, y - 5],
        [x, y + 5],
      ],
      0.65,
      0.7,
    );
  }
  for (let [x, y] of [
    [129, 46],
    [199, 15],
    [87, 240],
    [438, 40],
    [674, 59],
    [638, 220],
    [500, 227],
    [118, 156],
    [373, 265],
  ])
    ticks(x, y);
  c.setLineDash([4, 6]);
  path(
    [
      [36, 221],
      [686, 86],
    ],
    0.7,
    0.5,
  );
  path(
    [
      [136, 38],
      [136, 338],
    ],
    0.6,
    0.5,
  );
  path(
    [
      [661, 30],
      [661, 230],
    ],
    0.6,
    0.5,
  );
  c.setLineDash([]);
  c.translate(239, 171);
  c.rotate(-0.19);
  // Project each circular section onto an ellipse, with the shaft along the x-axis.
  const k = 0.69,
    pt = (x, r, t) => [x + k * r * Math.cos(t), r * Math.sin(t)];
  function ring(x, r, w = 0.7, a = 0.7, col = ink, fill = "") {
    oval(x, 0, k * r, r, w, a, col, fill);
  }
  function arc(x, r, t, u, w = 0.5, a = 0.7, col = ink) {
    let p = [];
    for (let i = 0; i <= 64; i++) p.push(pt(x, r, t + ((u - t) * i) / 64));
    path(p, w, a, col);
  }
  function bolts(x, r, count = 52, radius = 1, front = false) {
    for (let i = 0; i < count; i++) {
      let t = (tau * i) / count;
      if (!front && Math.cos(t) < 0) continue;
      let [xx, yy] = pt(x, r, t);
      oval(xx, yy, radius * 0.86, radius, 0.44, 0.8, bright, base);
    }
  }
  function shell(x, y, r, s = r, lines = 24, alpha = 0.55) {
    let p = [];
    for (let i = 0; i <= 72; i++) p.push(pt(y, s, pi * (i / 72 - 0.5)));
    for (let i = 72; i >= 0; i--) p.push(pt(x, r, pi * (i / 72 - 0.5)));
    let g = c.createLinearGradient(0, -r, 0, r);
    g.addColorStop(0, "#1a5786");
    g.addColorStop(0.3, "#103968");
    g.addColorStop(0.67, "#0b2d57");
    g.addColorStop(1, "#16487b");
    path(p, 0.82, 0.85, ink, g);
    for (let i = 0; i <= lines; i++) {
      let t = pi * (i / lines - 0.5);
      path([pt(x, r, t), pt(y, s, t)], 0.4, alpha, pale);
    }
  }
  function band(x, y, r, div = 32) {
    shell(x, y, r, r, div, 0.78);
    arc(x + 2, r, -pi / 2, pi / 2, 0.95, 0.8, bright);
    arc(y - 2, r, -pi / 2, pi / 2, 0.7, 0.7);
    bolts((x + y) / 2, r, div * 2, 0.78);
  }
  function tubes(p, w = 2) {
    path(p, w + 1.6, 0.94, ink);
    path(p, w, 0.95, "#0c315f");
    path(
      p.map(([x, y]) => [x, y - w * 0.31]),
      0.42,
      0.98,
      bright,
    );
  }
  let seed = 42;
  const rng = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
  function box(x, y, w, h) {
    const poly = (dx, dy, W, H) => [
      [dx, dy + 1],
      [dx + W - 2, dy],
      [dx + W, dy + H - 2],
      [dx + W - 2, dy + H],
      [dx + 1, dy + H],
      [dx, dy + 1],
    ];
    path(poly(x, y, w, h), 0.6, 0.87, ink, base);
    path(poly(x + 1.7, y + 1.4, w - 3.3, h - 3), 0.45, 0.7);
    for (let i = 4; i < h - 2; i += 2.6)
      path(
        [
          [x + 3, y + i],
          [x + w - 3, y + i],
        ],
        0.45,
        0.45,
      );
  }
  // Draw back to front, starting at the exhaust.
  shell(366, 432, 44, 15, 38);
  shell(324, 401, 73, 59, 48);
  band(391, 398, 61);
  shell(282, 346, 69, 75, 32);
  band(331, 341, 76);
  band(310, 316, 73);
  shell(211, 288, 65, 72, 32);
  band(279, 289, 73);
  band(247, 254, 70);
  shell(123, 221, 86, 65, 36);
  band(202, 213, 71);
  band(174, 183, 79);
  for (let i = 0; i < 46; i++) {
    let x = 152 + rng() * 205,
      y = (rng() - 0.5) * 119;
    box(x, y, 8 + 15 * rng(), 6 + 12 * rng());
  }
  for (let i = 0; i < 32; i++) {
    let x = 126 + rng() * 177,
      y = (rng() - 0.5) * 114,
      s = 8 + 22 * rng(),
      d = (rng() - 0.5) * 32;
    tubes(
      [
        [x, y],
        [x + s, y],
        [x + s + Math.abs(d) * 0.68, y + d],
        [x + s * 2 + 26, y + d],
      ],
      0.85 + 1.6 * rng(),
    );
  }
  for (let i = 0; i < 5; i++)
    tubes(
      [
        [130, 36 + i * 3],
        [212, 36 + i * 3],
        [240, 54 + i * 3],
        [319, 54 + i * 3],
        [350, 39 + i * 3],
        [381, 39 + i * 3],
      ],
      1.35,
    );
  for (let x of [233, 264, 307, 351]) {
    arc(x, 73, -1.35, 1.47, 3.5, 0.75);
    arc(x, 73, -1.35, 1.47, 2, 0.9, base);
  }
  for (let i = 0; i < 6; i++) {
    let x = 179 + i * 26;
    box(x, -78, 22, 14);
    tubes(
      [
        [x, -68],
        [x, -82],
        [x + 18, -82],
        [x + 24, -72],
      ],
      1.2,
    );
  }
  shell(75, 168, 133, 84, 48);
  band(143, 152, 96);
  shell(12, 112, 141, 135, 24);
  band(99, 111, 138);
  band(78, 84, 138);
  band(24, 31, 142);
  for (let i = 0; i < 8; i++) {
    let t = -1.39 + i * 0.395;
    for (let j = 0; j < 3; j++) path([pt(25, 142, t + j * 0.018), pt(98, 137, t + j * 0.018)], 0.62, 0.85);
    let p = pt(43, 140, t + 0.07);
    box(...p, 15, 7);
  }
  for (let i = 0; i < 4; i++) {
    let y = -80 + i * 3.7;
    tubes(
      [
        [80, y - 25],
        [137, y - 25],
        [159, y],
        [183, y],
        [205, y + 25],
        [239, y + 25],
      ],
      1.65,
    );
  }
  for (let [x, y] of [
    [114, -47],
    [123, -12],
    [117, 22],
    [105, 55],
    [89, 82],
  ]) {
    box(x, y, 47, 21);
    box(x + 33, y + 8, 19, 14);
    for (let j = 0; j < 2; j++) {
      let xx = x + 7 + j * 16;
      oval(xx, y + 10, 6, 7, 0.75, 0.88, ink, base);
      oval(xx, y + 10, 4, 5);
    }
  }
  for (let i = 0; i < 5; i++)
    tubes(
      [
        [50, 99 + i * 3],
        [110, 99 + i * 3],
        [148, 75 + i * 3],
        [191, 75 + i * 3],
        [215, 57 + i * 3],
        [242, 57 + i * 3],
      ],
      1.8,
    );
  band(0, 19, 143, 66);
  ring(0, 143, 1.2, 0.96, bright, "#0a2a50");
  for (let r of [142, 140, 136, 134, 133, 131, 129, 127, 125]) ring(0, r, r === 131 ? 1.35 : 0.57, 0.83);
  bolts(0, 138, 116, 1.06, true);
  // Clip the blades to the fan casing.
  c.save();
  c.beginPath();
  c.ellipse(0, 0, k * 125, 125, 0, 0, tau);
  c.clip();
  for (let i = 0; i < 90; i++) {
    let t = (tau * i) / 90;
    path([pt(30, 40, t + 0.12), pt(10, 131, t)], 0.5, 0.45);
  }
  for (let i = 0; i < 18; i++) {
    let t = (tau * i) / 18,
      blade = (v, u) =>
        pt(4 + u * (11 - 8 * v), 27 + 99 * v, t + 0.5 * v - 0.34 * Math.sin(v * pi) + u * (0.35 - 0.09 * v));
    let points = [];
    for (let j = 0; j <= 32; j++) points.push(blade(j / 32, 0));
    for (let j = 32; j >= 0; j--) points.push(blade(j / 32, 1));
    let a = blade(1, 0),
      b = blade(1, 1);
    let g = c.createLinearGradient(...a, ...b);
    g.addColorStop(0, "#2a689a");
    g.addColorStop(0.48, "#104479");
    g.addColorStop(1, "#081d3b");
    path(points, 1, 0.96, bright, g);
    for (let u of [0.045, 0.14, 0.26, 0.4, 0.56, 0.7, 0.86]) {
      let p = [];
      for (let j = 0; j <= 32; j++) p.push(blade(j / 32, u));
      path(p, u < 0.1 ? 0.8 : 0.45, u < 0.1 ? 0.94 : 0.65, u < 0.1 ? bright : ink);
    }
    for (let v of [0.28, 0.52, 0.75, 0.94]) path([blade(v, 0), blade(v, 1)], 0.4, 0.46);
  }
  c.restore();
  ring(5, 35, 1, 0.95, bright, base);
  ring(4, 33);
  ring(3, 29);
  bolts(4, 31, 30, 0.8, true);
  shell(-33, 2, 9, 28, 30, 0.94);
  ring(-33, 9, 1, 1, ink, base);
  ring(-34, 7);
  oval(-36, 0, 2, 3);
  for (let x of [-8, -13, -18]) arc(x, 28 + ((x - 2) * 19) / 35, -pi / 2, pi / 2, 0.55, 0.8);
  c.setLineDash([12, 5, 2, 5]);
  path(
    [
      [-171, 0],
      [490, 0],
    ],
    0.65,
    0.58,
  );
  path(
    [
      [0, -165],
      [0, 158],
    ],
    0.65,
    0.58,
  );
  c.setLineDash([]);
  arc(0, 154, 1.75, 4.8, 0.68, 0.62);
  arc(0, 162, 2.7, 4.6, 0.5, 0.4);
  for (let i = 0; i < 85; i++) {
    let t = 1.81 + i * 0.034;
    path([pt(0, 154, t), pt(0, i % 5 === 0 ? 161 : 157, t)], 0.6, 0.68);
  }
  c.rotate(0.19);
  for (let p of [
    [
      [-57, -76],
      [-105, -122],
      [-162, -122],
    ],
    [
      [145, -96],
      [179, -132],
      [246, -132],
    ],
    [
      [283, -18],
      [355, 45],
      [416, 45],
    ],
  ]) {
    path(p, 0.85, 0.87);
    oval(...p[0], 3.1, 3.1, 0.9, 0.95, bright, base);
    oval(...p[0], 1, 1, 0.8, 1, bright, bright);
    path([p[2], [p[2][0] - Math.sign(p[2][0]) * 17, p[2][1]]], 2, 0.9, "#5cddff");
  }
}
blueprint();
