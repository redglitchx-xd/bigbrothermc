import { BufferGeometry, Float32BufferAttribute, PlaneGeometry } from 'three'
import { Reflector } from './node_modules/three/examples/jsm/objects/Reflector.js'

export const lakeBoost = { value: 0 }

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
  surface.layers.set(1)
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

// A single planar pass for all lake tiles. The base Lambert ice stays opaque
// and receives directional shadows. Only the soft reflection is blended on top.
export function frozenLake(scene, cells, iceMap) {
  const positions = []
  for (const matrix of cells) {
    const [x, , z] = matrix.elements.slice(12, 15)
    // Local XY becomes world XZ after rotating the reflector horizontal.
    // Exclude the distant river; keep the lake's actual stepped shoreline.
    if (z < -21) continue
    for (const [a, b] of [
      [-1, -1],
      [1, -1],
      [1, 1],
      [-1, -1],
      [1, 1],
      [-1, 1],
    ]) {
      positions.push(x + a * 0.5, -z + b * 0.5, 0)
    }
  }
  const geometry = new BufferGeometry()
  geometry.setAttribute('position', new Float32BufferAttribute(positions, 3))
  const surface = new Reflector(geometry, {
    textureWidth: 576,
    textureHeight: 1024,
    multisample: 0,
    clipBias: 0.001,
    shader: {
      ...Reflector.ReflectorShader,
      uniforms: {
        ...Reflector.ReflectorShader.uniforms,
        frost: { value: null },
        uBoost: lakeBoost,
      },
      vertexShader: `uniform mat4 textureMatrix;
        varying vec4 projected;
        varying vec3 world;
        void main(){
          projected=textureMatrix*vec4(position,1.);
          world=(modelMatrix*vec4(position,1.)).xyz;
          gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);
        }`,
      fragmentShader: `uniform sampler2D tDiffuse, frost;uniform float uBoost;
        varying vec4 projected;
        varying vec3 world;
        void main(){
          vec2 uv=projected.xy/projected.w;
          vec2 stepUV=1.35/vec2(textureSize(tDiffuse,0));
          vec3 reflected=texture2D(tDiffuse,uv).rgb*4.*(1.+uBoost*.6);
          reflected+=texture2D(tDiffuse,uv+stepUV).rgb;
          reflected+=texture2D(tDiffuse,uv-stepUV).rgb;
          reflected+=texture2D(tDiffuse,uv+vec2(stepUV.x,-stepUV.y)).rgb;
          reflected+=texture2D(tDiffuse,uv+vec2(-stepUV.x,stepUV.y)).rgb;
          float grain=texture2D(frost,fract(vec2(world.x,-world.z)+.5)).g;
          float grazing=1.-abs(normalize(cameraPosition-world).y);
          float strength=clamp(mix(.25,.35,clamp(grazing*grazing-.32*grain,0.,1.))+uBoost*.4,0.,.85);
          gl_FragColor=vec4(reflected*.125,strength);
          #include <colorspace_fragment>
        }`,
    },
  })
  surface.material.uniforms.frost.value = iceMap
  surface.layers.set(1)
  surface.rotation.x = -Math.PI / 2
  surface.renderOrder = 2
  Object.assign(surface.material, {
    transparent: true,
    depthWrite: false,
    polygonOffset: true,
    polygonOffsetFactor: -1,
    polygonOffsetUnits: -1,
  })
  scene.add(surface)
  return surface
}
