$fn = 255;

// board dimensions
hole_r = 2.5;
board_x = 55;
board_y = 35;
board_y2 = 40;

// screw
screw_r = 2.5/2;
screw_l = 3;
head_r = screw_r*2;
screw_x = board_x - 2*hole_r;
screw_y = board_y - 2*hole_r;
screw_y2 = board_y2 - 2*hole_r;

// box
spacing = 2;
wall_t = 2;
wall_h = 17.5;
corner_radius = 2.5;
tht_space = 1.5;
case_h = wall_h + tht_space;

wall_lip_w = 1;
wall_lip_h = 0.5;
wall_lip_margin = 0.1;

hole_h = 10;

module pcb(){
    origin_x = 27.5;
    origin_y = 20;

    color("green")
        translate([origin_x, origin_y, 0])
            import("../altherma/altherma.stl");
}

module screws(){
    module screw(){
        cylinder(h=screw_l, r=screw_r);
        translate([0,0,screw_l])scale([1,1,1/2])difference(){
            sphere(head_r);
            translate([-head_r, -head_r, -head_r])cube([2*head_r, 2*head_r, head_r]);
            translate([0, 0, head_r-screw_r])cylinder(h=screw_r, r = screw_r, $fn=6);
        }
    }
    translate([hole_r, hole_r, -screw_l+head_r/2])screw();
    translate([screw_x + hole_r, hole_r, -screw_l+head_r/2])screw();
    translate([screw_x + hole_r, screw_y + hole_r, -screw_l+head_r/2])screw();
    translate([hole_r, screw_y2 + hole_r, -screw_l+head_r/2])screw();
}

module board_support(){
    support_r = screw_r + 1.5;

    module support(){
        difference(){
            cylinder(h=tht_space, r=support_r);
            translate([0, 0, 0])cylinder(h=tht_space, r=screw_r);
        }        
    }
    translate([hole_r, hole_r, -tht_space])support();
    translate([screw_x + hole_r, hole_r, -tht_space])support();
    translate([screw_x + hole_r, screw_y + hole_r, -tht_space])support();
    translate([hole_r, screw_y2 + hole_r, -tht_space])support();
}


module rounded_square(height, sidespace, cr){
    module corner(){
        cylinder(h=height, r=cr);
    }
    
    hull(){
        translate([cr - sidespace,cr - sidespace, 0])corner();
        translate([board_x - cr + sidespace, cr - sidespace, 0])corner();
        translate([board_x - cr + sidespace, board_y2 - cr + sidespace, 0])corner();
        translate([cr - sidespace, board_y2 - cr + sidespace, 0])corner();
    }
}

module case(){
    difference(){
        union(){
            translate([0,0,-tht_space-wall_t])
                rounded_square(
                    case_h,
                    spacing + wall_t - wall_lip_w - wall_lip_margin,
                    corner_radius + wall_t - wall_lip_w);
            translate([0,0,-tht_space - wall_t])
                rounded_square(
                    case_h - wall_lip_h - wall_lip_margin,
                    spacing + wall_t,
                    corner_radius + wall_t);
        }
        translate([0,0,-tht_space])
            rounded_square(case_h, spacing, corner_radius);
    }
}

module case_holes(){
    module hole(width, radius){
        translate([0, 0, hole_h])hull(){
            rotate([0,90,0])cylinder(h=10,r=radius);
            translate([0, width, 0])rotate([0,90,0])cylinder(h=10,r=radius);
        }
    }
    
    hole_r = 2;
    
    translate([-spacing - wall_t - 1, 10, 0])hole(5, hole_r);
    translate([board_x-spacing - wall_t - 1, 9, 0])hole(8.5, hole_r);
}

//Assembly
pcb();
difference(){
    case();
    case_holes();
}
board_support();
color("grey")screws();
