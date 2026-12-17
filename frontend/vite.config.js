import tailwindcss from '@tailwindcss/vite'
import {fileURLToPath} from 'node:url'
export default {
  plugins:[tailwindcss()],
  resolve:{alias:{'@':fileURLToPath(new URL('.',import.meta.url))}},
  server:{host:'127.0.0.1',port:5173,strictPort:true,proxy:{'/health':'http://127.0.0.1:8000'}}
}
