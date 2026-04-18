/// <reference types="vite/client" />

declare module '*.glb' {
  const src: string;
  export default src;
}

declare module '*.ktx2' {
  const src: string;
  export default src;
}

declare module '*.bin' {
  const src: string;
  export default src;
}
