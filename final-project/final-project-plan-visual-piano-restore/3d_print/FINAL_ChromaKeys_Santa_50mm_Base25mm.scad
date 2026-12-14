// FINAL ChromaKeys Santa
// 50 mm total height with an exact 25 mm diameter flat base.

$fn = 36;

module ellipsoid(size_xyz) {
  scale([size_xyz[0], size_xyz[1], size_xyz[2]]) sphere(r=1);
}

union() {
  cylinder(h=3, r=12.5);
  translate([0,0,3]) cylinder(h=25, r1=11.5, r2=7);

  translate([-8,0,20]) ellipsoid([3.5,4.2,7]);
  translate([ 8,0,20]) ellipsoid([3.5,4.2,7]);

  translate([0,0,32.5]) sphere(r=5);
  translate([0,-4.2,30.8]) ellipsoid([4.1,2.3,5.2]);
  translate([0,-5,33.2]) sphere(r=1.2);

  translate([0,0,37]) cylinder(h=2, r=6);
  translate([0,0,39]) cylinder(h=7, r1=5.3, r2=0.9);
  translate([0,0,48.25]) sphere(r=1.75);
}
