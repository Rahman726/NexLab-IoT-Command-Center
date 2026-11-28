const times = ['09:00', '10:00', '11:00', '12:00', '13:00', '14:00', '15:00', '16:00', '17:00', '18:00', '19:00', 'Now']
const temperatures = [21.2, 21.8, 22.1, 23.3, 24.5, 24.1, 25.7, 24.8, 23.9, 24.3, 23.6, 23.8]
const humidities = [46, 45, 47, 50, 48, 52, 54, 51, 49, 48, 50, 48]

export const createInitialReadings = () => times.map((time, index) => ({
  time, temperature: temperatures[index], humidity: humidities[index],
}))

export const initialDevices = [
  { id: 'node-01', name: 'Living Room Hub', location: 'Main residence · Zone A', type: 'hub', online: true, temperature: 22.8, humidity: 46, battery: 98, signal: 94 },
  { id: 'node-02', name: 'Greenhouse Sensor', location: 'Garden · Zone B', type: 'plant', online: true, temperature: 27.4, humidity: 68, battery: 82, signal: 86 },
  { id: 'node-03', name: 'Workshop Node', location: 'Workshop · Zone C', type: 'workshop', online: false, temperature: 24.6, humidity: 43, battery: 21, signal: 0 },
  { id: 'node-04', name: 'Server Room Monitor', location: 'Lab · Zone D', type: 'server', online: true, temperature: 21.9, humidity: 39, battery: 100, signal: 99 },
]

export const initialControls = { climate: true, growLights: false, ventilation: true, mainPower: true }

export const initialAlerts = [
  { id: 'alert-01', title: 'Temperature rising', detail: 'Greenhouse Sensor · Above 27°C', time: '2 min ago', level: 'warning', icon: 'temperature' },
  { id: 'alert-02', title: 'Device went offline', detail: 'Workshop Node · Connection lost', time: '18 min ago', level: 'critical', icon: 'offline' },
  { id: 'alert-03', title: 'Battery running low', detail: 'Workshop Node · 21% remaining', time: '34 min ago', level: 'info', icon: 'battery' },
]
