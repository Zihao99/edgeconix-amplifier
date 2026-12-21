// ECA-1 Rev A, mm. Fit study only. +Y points toward rear connectors.
$fn=48;
w=200; d=150; h=60;
bw=3937*.0254; bd=3740*.0254;
rear_gap=8; // provisional pending connector reach and harness check
x0=(w-bw)/2; y0=d-2-rear_gap-bd;
assert(y0>3 && h-3-(2+6+1.6+38)>0);
color("silver",.35) {
    cube([w,d,2]);
    for (x=[0,w-2]) translate([x,0,2]) cube([2,d,h-5]);
    translate([0,0,2]) cube([w,3,h-5]);
    translate([0,d-2,2]) cube([w,2,h-5]);
    translate([0,0,h-3]) cube([w,d,3]);
}
module mounts() {
    for (x=[177,3760],y=[177,3563])
        translate([x*.0254,y*.0254,0]) children();
}
translate([x0,y0,2]) {
    color("gold") mounts() difference() {
        cylinder(h=6,d=5.5);
        translate([0,0,-.1]) cylinder(h=6.2,d=3);
    }
    translate([0,0,6]) {
        color("teal") difference() {
            cube([bw,bd,1.6]);
            mounts() translate([0,0,-.1]) cylinder(h=2,d=126*.0254);
        }
        // Height allowance, not the populated board or final heatsink.
        color("orange",.18) translate([0,0,1.6]) cube([bw,bd,38]);
    }
}
