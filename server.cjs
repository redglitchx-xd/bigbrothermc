const http = require('node:http'),
  fs = require('node:fs'),
  path = require('node:path')
const types = {
  '.html': 'text/html',
  '.css': 'text/css',
  '.js': 'text/javascript',
  '.mjs': 'text/javascript',
  '.png': 'image/png',
  '.svg': 'image/svg+xml',
  '.mp3': 'audio/mpeg',
  '.m4a': 'audio/mp4',
  '.mp4': 'video/mp4',
  '.woff2': 'font/woff2',
  '.json': 'application/json',
}
function server() {
  return http.createServer((req, res) => {
    const name = req.url.split('?')[0].slice(1) || 'index.html'
    const mime = types[path.extname(name)]
    if (
      !mime ||
      !/^[\w./@-]+$/.test(name) ||
      name.includes('..') ||
      name.startsWith('.') ||
      name.startsWith('/') ||
      !['GET', 'HEAD'].includes(req.method)
    ) {
      res.writeHead(404)
      return res.end()
    }
    fs.stat(name, (err, stat) => {
      if (err || !stat.isFile()) {
        res.writeHead(404)
        return res.end()
      }
      res.setHeader('Content-Type', mime)
      res.setHeader('Cache-Control', 'no-cache')
      res.setHeader('Accept-Ranges', 'bytes')
      const range = /^bytes=(\d+)-(\d*)$/.exec(req.headers.range)
      const start = range ? Number(range[1]) : 0,
        end = Math.min(stat.size - 1, range?.[2] ? Number(range[2]) : Infinity)
      if (start > end) {
        res.writeHead(416)
        return res.end()
      }
      if (range) {
        res.statusCode = 206
        res.setHeader('Content-Range', `bytes ${start}-${end}/${stat.size}`)
      }
      res.setHeader('Content-Length', end - start + 1)
      if (req.method === 'HEAD') return res.end()
      const file = fs.createReadStream(name, { start, end })
      file.on('error', () => res.destroy())
      res.on('close', () => file.destroy())
      file.pipe(res)
    })
  })
}
module.exports = server
if (require.main === module)
  server().listen(Number(process.env.PORT || 8080), '0.0.0.0')
