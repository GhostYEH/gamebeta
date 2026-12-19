shader_type spatial;
render_mode cull_disabled, unshaded, fog_disabled;
uniform int weather = 0;
varying vec3 tint;
void vertex() {
    float i=float(INSTANCE_ID);
    float v=fract(i*.79143);
    float fall=(weather==1?1.55: .72) * (weather==2 || weather==4 ? -1. : 1.);
    vec3 p=MODEL_MATRIX[3].xyz;
    p.xz=CAMERA_POSITION_WORLD.xz + mod(p.xz-CAMERA_POSITION_WORLD.xz +vec2(19.+TIME*.48,19.),38.)-19.;
    p.xz+=vec2(sin(TIME*1.5+i),cos(TIME*.78+i))*.55;
    p.y=CAMERA_POSITION_WORLD.y + mod(v*18.-TIME*fall*(.65+v*.5),18.)-9.;
    float scale=(weather==1?.082:.115)*(.32+.68*v);
    scale*=smoothstep(1.,5.,distance(p,CAMERA_POSITION_WORLD));
    tint=weather==1?vec3(.94,.98,1.):(weather==2?vec3(1.,.46,.08):(weather==3?vec3(1.,.69,.18):(weather==4?vec3(.5,.83,1.):mix(vec3(1.,.73,.74),vec3(1.,.94,.63),v))));
    float a=i+TIME*(1.+v);
    vec2 q=VERTEX.xy*vec2(1.,weather==1?1.:.54+sin(a)*.25);
    vec2 b=mat2(vec2(cos(a),sin(a)),vec2(-sin(a),cos(a)))*q;
    POSITION=PROJECTION_MATRIX*(VIEW_MATRIX*vec4(p,1.)+vec4(b*scale,0.,0.));
}
void fragment() { if(distance(UV,vec2(.5))>.47)discard; ALBEDO=tint; }
