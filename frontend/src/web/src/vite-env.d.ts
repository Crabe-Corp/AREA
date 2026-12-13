/// <reference types="vite/client" />

interface ImportMetaEnv {
  readonly VITE_CRABE_API_URL?: string;
}

interface ImportMeta {
  readonly env: ImportMetaEnv;
}
