// ChromaKeys Santa figurine
// Approx. 70 mm tall, 42 mm base diameter, flat bottom.
// Intended for single-piece FDM printing and APDS-9960 proximity activation.

$fn = 36;

module ellipsoid(size_xyz) {
  scale([size_xyz[0], size_xyz[1], size_xyz[2]]) sphere(r=1);
}

union() {
  // Stable flat base
  cylinder(h=4, r=21);

  // Coat/body
  translate([0,0,4]) cylinder(h=38, r1=18, r2=12);

  // Rounded arms kept close to the body for easy printing
  translate([-14,0,29]) ellipsoid([6,7,13]);
  translate([ 14,0,29]) ellipsoid([6,7,13]);

  // Head
  translate([0,0,49]) sphere(r=10);

  // Beard on the front (-Y side)
  translate([0,-8,44]) ellipsoid([8,4,10]);

  // Nose
  translate([0,-9.5,50]) sphere(r=2.2);

  // Hat brim and hat
  translate([0,0,57]) cylinder(h=3, r=11.5);
  translate([0,0,60]) cylinder(h=11, r1=10, r2=1.5);
  translate([0,0,72]) sphere(r=3);
}
