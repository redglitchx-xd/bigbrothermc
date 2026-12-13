import * as T from 'three'
// Sunset follows the same direction as the key light. Use screen-independent
// angular coordinates so a turn or a change in lens never moves the sun.
export function twilight(scene, renderer, sun, leaf, plants, water, lava) {
  const time = { value: 0 },
    direction = { value: new T.Vector3() }
  const sky = new T.Mesh(
    new T.SphereGeometry(70, 32, 18),
    new T.ShaderMaterial({
      side: T.BackSide,
      depthWrite: false,
      uniforms: { time, direction },
      vertexShader: `varying vec3 ray;
  void main(){ray=position;gl_Position=projectionMatrix*vec4(mat3(viewMatrix)*position,1.);}`,
      fragmentShader: `varying vec3 ray;uniform float time;uniform vec3 direction;
  float hash(vec2 p){return fract(sin(dot(p,vec2(41.3,289.1)))*43758.21);}
  void main(){
    vec3 d=normalize(ray);float y=max(0.,d.y);
    vec3 c=mix(vec3(1.,.53,.28),vec3(.8,.23,.29),smoothstep(.025,.32,y));
    c=mix(c,vec3(.14,.14,.42),smoothstep(.22,.67,y));
    c=mix(c,vec3(.039,.057,.21),smoothstep(.53,.96,y));
    vec3 right=normalize(cross(direction,vec3(0,1,0)));
    vec2 a=abs(vec2(dot(d,right),dot(d,cross(right,direction))));
    float r=length(d-direction);
    c+=vec3(1.,.27,.04)*exp(-r*5.)+vec3(.62,.5,.1)*exp(-r*15.);
    if(max(a.x,a.y)<.064&&r<.2)c=vec3(1.,1.,.84);
    vec2 cloud=floor((d.xz/max(.04,y)+vec2(time*.014,0.))*vec2(5.,14.));
    float noise=hash(floor(cloud/5.))*.6+hash(floor(cloud/2.))*.28+hash(cloud)*.12;
    c=mix(c,vec3(1.,.68,.53),step(.7,noise)*.28*smoothstep(.14,.35,r)*smoothstep(.02,.18,y)*(1.-smoothstep(.37,.8,y)));
    vec2 cell=(d.xz/(y+.12))*80.;
    if(hash(floor(cell))>.994 &&length(fract(cell)-.5)<.13)c+=vec3(.44)*smoothstep(.4,.8,y);
    gl_FragColor=vec4(c,1.);
    #include <colorspace_fragment>
  }`,
    }),
  )
  sky.renderOrder = -100
  sky.frustumCulled = false
  scene.add(sky)
  // Move shared vertices in world space, rather than shifting whole trees.
  for (const mat of [leaf, ...plants]) {
    mat.onBeforeCompile = (s) => {
      s.uniforms.time = time
      s.vertexShader =
        'uniform float time;\n' +
        s.vertexShader.replace(
          '#include <begin_vertex>',
          `#include <begin_vertex>
   vec3 p=(instanceMatrix*vec4(position,1.)).xyz;
   float w=sin(time*1.72+p.x*.85+p.z*.45)+.38*sin(time*3.2+p.y*1.7);
   transformed+=transpose(mat3(instanceMatrix))*vec3(w*${mat === leaf ? '.044' : 'uv.y*.092'},0.,0.);`,
        )
    }
    mat.customProgramCacheKey = () => (mat === leaf ? 'oakWind' : 'meadowWind')
  }
  water.onBeforeCompile = (s) => {
    s.uniforms.time = time
    s.fragmentShader =
      'uniform float time;\n' +
      s.fragmentShader.replace(
        '#include <opaque_fragment>',
        `vec2 cell=floor(vMapUv*vec2(16.,512.));
   float shimmer=sin(cell.x*.55+time*2.1+sin(cell.y*1.8))+cos(cell.y*2.3-time);
   outgoingLight+=vec3(.055,.21,.32)+vec3(.85,.58,.31)*smoothstep(1.68,2.,shimmer);
   #include <opaque_fragment>`,
      )
  }
  lava.onBeforeCompile = (s) => {
    s.uniforms.time = time
    s.fragmentShader =
      'uniform float time;\n' +
      s.fragmentShader.replace(
        '#include <opaque_fragment>',
        `outgoingLight+=vec3(.7,.18,.01)*smoothstep(.38,.9,diffuseColor.g+sin(time*3.)*.12);
   #include <opaque_fragment>`,
      )
  }
  return (t) => {
    time.value = t
    direction.value.set(-0.175, 0.344 - (0.102 * t) / 60, -1).normalize()
    sun.position.copy(direction.value).multiplyScalar(22)
    sun.intensity = 3.95 - t * 0.01
    // Reuse the static woodland shadow atlas. Moving actors have separate contacts.
    if (!sun.shadow.map) renderer.shadowMap.needsUpdate = true
  }
}
