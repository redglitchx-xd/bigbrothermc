import { PlaneGeometry } from 'three'
import { Reflector } from './node_modules/three/examples/jsm/objects/Reflector.js'

// One horizontal mirror pass for a contiguous body of water. The oblique
// near plane in Reflector excludes the bottom of the channel. Blend the
// reflected world over the animated pack texture, not a painted sky map.
export function waterSurface(scene) {
  const surface = new Reflector(new PlaneGeometry(1, 1), {
    textureWidth: 576,
    textureHeight: 1024,
    multisample: 0,
    clipBias: 0.001,
    shader: {
      ...Reflector.ReflectorShader,
      uniforms: {
        ...Reflector.ReflectorShader.uniforms,
        seconds: { value: 0 },
      },
      vertexShader: `uniform mat4 textureMatrix;
   varying vec4 projected; varying vec3 world;
   void main(){projected=textureMatrix*vec4(position,1.);
    world=(modelMatrix*vec4(position,1.)).xyz;
    gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}`,
      fragmentShader: `uniform sampler2D tDiffuse;uniform float seconds;
    varying vec4 projected;varying vec3 world;
    void main(){
     vec2 cell=floor(world.xz*32.)/32.;
     vec2 ripple=vec2(sin(11.*cell.y+seconds*2.),cos(17.*cell.x+7.*cell.y-seconds*2.7));
     vec2 uv=projected.xy/projected.w+.0018*ripple;
     vec3 reflection=texture2D(tDiffuse,uv).rgb;
     float grazing=1.-abs(normalize(cameraPosition-world).y);
     gl_FragColor=vec4(reflection,.275+.51*pow(grazing,2.));
     #include <colorspace_fragment>
    }`,
    },
  })
  surface.rotation.x = -Math.PI / 2
  surface.material.transparent = true
  surface.material.depthWrite = false
  surface.renderOrder = 3
  scene.add(surface)
  return (seconds, xMin, xMax, y, visible) => {
    surface.visible = visible
    surface.position.set((xMin + xMax) / 2, y + 0.002, 0)
    surface.scale.x = xMax - xMin
    surface.material.uniforms.seconds.value = seconds
  }
}
