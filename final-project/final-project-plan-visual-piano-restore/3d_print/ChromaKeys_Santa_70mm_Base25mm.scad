// ChromaKeys compact Santa
// Approx. 70 mm tall with an exact 25 mm diameter flat base.

$fn = 36;

module ellipsoid(size_xyz) {
  scale([size_xyz[0], size_xyz[1], size_xyz[2]]) sphere(r=1);
}

union() {
  // Exact 25 mm diameter base
  cylinder(h=3, r=12.5);

  // Narrow coat/body kept inside the small base
  translate([0,0,3]) cylinder(h=37, r1=11.5, r2=8);

  // Arms
  translate([-9,0,28]) ellipsoid([4,5,10]);
  translate([ 9,0,28]) ellipsoid([4,5,10]);

  // Head and beard
  translate([0,0,46]) sphere(r=7);
  translate([0,-5.7,43]) ellipsoid([5.5,3,7]);
  translate([0,-6.8,47]) sphere(r=1.6);

  // Hat
  translate([0,0,52]) cylinder(h=2.5, r=8);
  translate([0,0,54.5]) cylinder(h=11.5, r1=7, r2=1.2);
  translate([0,0,68]) sphere(r=2.5);
}
