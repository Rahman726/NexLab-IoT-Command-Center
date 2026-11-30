import { existsSync } from 'node:fs'
import { spawn } from 'node:child_process'
import { dirname, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'

const scriptDirectory = dirname(fileURLToPath(import.meta.url))
const frontendDirectory = resolve(scriptDirectory, '..')
const projectDirectory = resolve(frontendDirectory, '..')
const backendDirectory = resolve(projectDirectory, 'backend')
const windows = process.platform === 'win32'
const backendPython = resolve(
  backendDirectory,
  windows ? '.venv/Scripts/python.exe' : '.venv/bin/python',
)
const viteCli = resolve(frontendDirectory, 'node_modules/vite/bin/vite.js')

if (!existsSync(backendPython)) {
  console.error('Backend environment not found. Set up backend/.venv first (see backend/README.md).')
  process.exit(1)
}

if (!existsSync(viteCli)) {
  console.error('Frontend dependencies not found. Run npm install in frontend/ first.')
  process.exit(1)
}

const services = []
let stopping = false

function stop(exitCode = 0) {
  if (stopping) return
  stopping = true
  process.exitCode = exitCode
  for (const service of services) {
    if (service.exitCode === null) service.kill()
  }
}

function launch(label, command, args, cwd) {
  const service = spawn(command, args, { cwd, stdio: 'inherit' })
  services.push(service)
  service.once('error', (error) => {
    console.error(`${label} failed to start: ${error.message}`)
    stop(1)
  })
  service.once('exit', (code, signal) => {
    if (!stopping) {
      console.error(`${label} stopped${signal ? ` (${signal})` : ''}.`)
      stop(code ?? 1)
    }
  })
  return service
}

process.once('SIGINT', () => stop(0))
process.once('SIGTERM', () => stop(0))

launch(
  'FastAPI',
  backendPython,
  ['-m', 'uvicorn', 'app.main:app', '--host', '127.0.0.1', '--port', '8002', '--http', 'h11'],
  backendDirectory,
)
launch(process.execPath, process.execPath, [viteCli, '--configLoader', 'native', '--bypass-lock', '--port', '5173'], frontendDirectory)
