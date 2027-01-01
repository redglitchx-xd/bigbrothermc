import * as T from 'three'
// Episode 2 sky: Episode 1's twilight shader (twilight.js) extended with the
// storm (42 s) and night (86 s) beats from the Episode 2 timeline. Until the
// storm arrives (storm = night = flash = 0) every pixel matches Episode 1:
// sunset follows the key light direction, screen-independent angular
// coordinates, drifting cloud cells and the same sun disc/glow.
export function twilight2(scene, renderer, sun, leaves, plants) {
  const time = { value: 0 },
    direction = { value: new T.Vector3() },
    stormU = { value: 0 },
    nightU = { value: 0 },
    flashU = { value: 0 }
  const sky = new T.Mesh(
    new T.SphereGeometry(70, 32, 18),
    new T.ShaderMaterial({
      side: T.BackSide,
      depthWrite: false,
      uniforms: { time, direction, storm: stormU, night: nightU, flash: flashU },
      vertexShader: `varying vec3 ray;
  void main(){ray=position;gl_Position=projectionMatrix*vec4(mat3(viewMatrix)*position,1.);}`,
      fragmentShader: `varying vec3 ray;uniform float time,storm,night,flash;uniform vec3 direction;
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
    vec3 cloudCol=mix(vec3(1.,.68,.53),vec3(.42,.46,.58),storm);
    c=mix(c,cloudCol,step(.7,noise)*.28*smoothstep(.14,.35,r)*smoothstep(.02,.18,y)*(1.-smoothstep(.37,.8,y)));
    vec2 cell=(d.xz/(y+.12))*80.;
    if(hash(floor(cell))>.994 &&length(fract(cell)-.5)<.13)c+=vec3(.44)*smoothstep(.4,.8,y)*mix(1.,2.4,night);
    vec3 stormSky=mix(vec3(.34,.38,.48),vec3(.15,.18,.29),smoothstep(.02,.8,y));
    stormSky+=vec3(.5,.45,.4)*exp(-r*3.)*(1.-storm*.4);
    c=mix(c,stormSky,storm);
    vec3 nightSky=mix(vec3(.055,.075,.19),vec3(.008,.012,.05),smoothstep(.0,.9,y));
    c=mix(c,nightSky,night);
    c+=vec3(.7,.75,.95)*flash*(1.-night*.5);
    gl_FragColor=vec4(c,1.);
    #include <colorspace_fragment>
  }`,
    }),
  )
  sky.renderOrder = -100
  sky.frustumCulled = false
  scene.add(sky)
  // Wind sway shared with Episode 1: shared vertices move in world space.
  for (const mat of [...leaves, ...plants]) {
    mat.onBeforeCompile = (s) => {
      s.uniforms.time = time
      s.vertexShader =
        'uniform float time;\n' +
        s.vertexShader.replace(
          '#include <begin_vertex>',
          `#include <begin_vertex>
   vec3 p=(instanceMatrix*vec4(position,1.)).xyz;
   float w=sin(time*1.72+p.x*.85+p.z*.45)+.38*sin(time*3.2+p.y*1.7);
   transformed+=transpose(mat3(instanceMatrix))*vec3(w*${leaves.includes(mat) ? '.044' : 'uv.y*.092'},0.,0.);`,
        )
    }
    mat.customProgramCacheKey = () =>
      (leaves.includes(mat) ? 'oakWind' : 'meadowWind') + ':ep2'
  }
  const sunDay = new T.Color(0xffbf86),
    sunMoon = new T.Color(0x9db8ff)
  return (t, storm = 0, night = 0, flash = 0) => {
    time.value = t
    stormU.value = storm
    nightU.value = night
    flashU.value = flash
    direction.value.set(-0.175, 0.344 - (0.102 * Math.min(t, 60)) / 60, -1).normalize()
    sun.position.copy(direction.value).multiplyScalar(40)
    // Episode 1 ramp 3.95 - 0.01*t, held at the storm beat (42 s), then the
    // storm dims the key and night hands over to faint moonlight.
    let inten = (3.95 - 0.01 * Math.min(t, 42)) * (1 - 0.62 * storm)
    inten = inten * (1 - night) + 0.5 * night
    sun.intensity = inten
    sun.color.copy(sunDay).lerp(sunMoon, night)
    if (!sun.shadow.map) renderer.shadowMap.needsUpdate = true
  }
}
