// ChromaKeys compact Santa
// Approx. 55 mm total height with an exact 25 mm diameter flat base.

$fn = 36;

module ellipsoid(size_xyz) {
  scale([size_xyz[0], size_xyz[1], size_xyz[2]]) sphere(r=1);
}

union() {
  cylinder(h=3, r=12.5);
  translate([0,0,3]) cylinder(h=28, r1=11.5, r2=7.5);

  translate([-8.5,0,22]) ellipsoid([3.8,4.5,8]);
  translate([ 8.5,0,22]) ellipsoid([3.8,4.5,8]);

  translate([0,0,36]) sphere(r=5.5);
  translate([0,-4.6,34]) ellipsoid([4.5,2.5,5.8]);
  translate([0,-5.5,37]) sphere(r=1.3);

  translate([0,0,41]) cylinder(h=2, r=6.5);
  translate([0,0,43]) cylinder(h=8.5, r1=5.8, r2=1);
  translate([0,0,53]) sphere(r=2);
}
