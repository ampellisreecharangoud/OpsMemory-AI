import {compile} from 'tailwindcss'
import {readFileSync as read,writeFileSync as write,mkdirSync} from 'node:fs'
import {execFileSync} from 'node:child_process'
import {createRequire} from 'node:module'
const require=createRequire(import.meta.url)
const text=file=>read(file,'utf8')
const css=text('styles.css').replace('@import "tailwindcss";',()=>text(require.resolve('tailwindcss/index.css')))
const compiler=await compile(css)
const sources=text('main.tsx')+' '+text('components/ui/animated-shader-hero.tsx')
const styles=compiler.build([...new Set(sources.match(/[A-Za-z0-9-]+(?:[:/][A-Za-z0-9-]+)*/g))])
const js=execFileSync(process.env.ESBUILD_BINARY_PATH||'esbuild',['main.tsx','--bundle','--minify','--legal-comments=inline'],{encoding:'utf8'})
const html=text('index.html').replace('<link rel="stylesheet" href="./styles.css">',()=>'<style>'+styles+'</style>')
  .replace('<script type="module" src="./main.tsx"></script>',()=>'<script type="module">'+js.replaceAll('<script>',String.raw`\x3cscript>`).replace(/<\/script/gi,'<\\/script')+'</script>')
mkdirSync('dist',{recursive:true})
write('dist/index.html',html)
write('../solo/dashboard.bundle',html)
