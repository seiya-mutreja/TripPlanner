// Scrapbook embellishments: postage stamps, a postmark, a compass rose and a map backdrop.
// All are decorative SVG, hidden from screen readers.
import { useId } from 'react'

// Same palette as the CSS tokens in index.css
const C = {
  sage900: '#4a5440',
  sage700: '#5f6b52',
  sage500: '#87907a',
  sage300: '#a9b49e',
  sage100: '#c9d4bc',
  sand: '#f8dda4',
  mustard300: '#e8c47f',
  mustard500: '#d4a957',
  peach: '#f7c9ae',
  blush: '#e9ae96',
  clay: '#cc8a6c',
  terracotta: '#a86c4f',
  paper: '#fff9ec',
  ink: '#3f4436',
}

// Stamp artwork, drawn in a 56 x 68 box
const STAMP_ART = {
  balloon: (
    <>
      <rect width="56" height="68" fill={C.sage100} />
      <ellipse cx="12" cy="20" rx="8" ry="3" fill={C.paper} />
      <ellipse cx="45" cy="44" rx="7" ry="2.5" fill={C.paper} />
      <path d="M28 12C18 12 13 19 13 26c0 8 9 13 12 18h6c3-5 12-10 12-18 0-7-5-14-15-14Z" fill={C.blush} />
      <path d="M28 12c-4 6-4 25-3 32h6c1-7 1-26-3-32Z" fill={C.mustard300} />
      <path d="M25 44l.5 5M31 44l-.5 5" stroke={C.ink} strokeWidth="0.8" />
      <rect x="24.5" y="49" width="7" height="5" rx="1" fill={C.terracotta} />
    </>
  ),
  mountains: (
    <>
      <rect width="56" height="68" fill={C.peach} />
      <circle cx="39" cy="19" r="7" fill={C.mustard500} />
      <polygon points="0,54 18,26 29,41 37,31 56,54 56,68 0,68" fill={C.sage700} />
      <polygon points="18,26 14,32 17,31 19,33 22,30.5" fill={C.paper} />
      <path d="M0 57q14-9 28-2t28-2v15H0Z" fill={C.sage500} />
    </>
  ),
  plane: (
    <>
      <rect width="56" height="68" fill={C.sage300} />
      <ellipse cx="14" cy="18" rx="9" ry="3" fill={C.paper} />
      <ellipse cx="42" cy="48" rx="8" ry="2.5" fill={C.paper} />
      <path d="M5 52c10-3 12-14 22-17" stroke={C.paper} strokeWidth="1.2" strokeDasharray="2 2.5" fill="none" />
      <path d="M26 30l24-11-8 20-5-7Z" fill={C.paper} stroke={C.terracotta} strokeWidth="1.2" strokeLinejoin="round" />
      <path d="M37 32l13-13" stroke={C.terracotta} strokeWidth="1.2" />
    </>
  ),
}

export function Stamp({ art = 'balloon', value = '45¢', label = 'AIR MAIL', tilt = -4, className = '' }) {
  return (
    <div className={`stamp ${className}`} style={{ '--tilt': `${tilt}deg` }} aria-hidden="true">
      <svg className="stamp-art" viewBox="0 0 56 68">
        {STAMP_ART[art]}
        <text x="4" y="10" fontFamily="Courier Prime, monospace" fontSize="8" fontWeight="700" fill={C.ink}>
          {value}
        </text>
        <rect y="58" width="56" height="10" fill={C.paper} />
        <text
          x="28"
          y="65.5"
          textAnchor="middle"
          fontFamily="Courier Prime, monospace"
          fontSize="6"
          fontWeight="700"
          letterSpacing="1"
          fill={C.ink}
        >
          {label}
        </text>
      </svg>
    </div>
  )
}

// Round postmark with the text around the ring, today's month/year in the middle,
// and wavy cancellation lines trailing to the right
export function Postmark({ label = 'TRIP PLANNER • PAR AVION • ', className = '' }) {
  const ringId = useId()
  const now = new Date()
  const month = now.toLocaleString('en', { month: 'short' }).toUpperCase()
  return (
    <svg className={`postmark ${className}`} viewBox="0 0 176 90" aria-hidden="true">
      <g fill="none" stroke={C.sage700} strokeWidth="1.6">
        <circle cx="45" cy="45" r="40" />
        <circle cx="45" cy="45" r="28" />
        <path d="M90 28q8-6 16 0t16 0 16 0 16 0 16 0" />
        <path d="M90 40q8-6 16 0t16 0 16 0 16 0 16 0" />
        <path d="M90 52q8-6 16 0t16 0 16 0 16 0 16 0" />
        <path d="M90 64q8-6 16 0t16 0 16 0 16 0 16 0" />
      </g>
      <path id={ringId} d="M45 45m-32 0a32 32 0 1 1 64 0a32 32 0 1 1-64 0" fill="none" />
      <g fontFamily="Courier Prime, monospace" fontWeight="700" fill={C.sage700}>
        <text fontSize="8.5">
          <textPath href={`#${ringId}`} textLength="196" lengthAdjust="spacing">
            {label}
          </textPath>
        </text>
        <text x="45" y="44" textAnchor="middle" fontSize="12">{month}</text>
        <text x="45" y="57" textAnchor="middle" fontSize="10">{now.getFullYear()}</text>
      </g>
    </svg>
  )
}

export function Compass({ className = '' }) {
  return (
    <svg className={`compass ${className}`} viewBox="0 0 120 120" aria-hidden="true">
      <circle cx="60" cy="60" r="56" fill={C.paper} stroke={C.sage500} strokeWidth="1.5" />
      <circle cx="60" cy="60" r="44" fill="none" stroke={C.sage300} strokeWidth="1" strokeDasharray="2 4" />
      <g transform="rotate(45 60 60)">
        <polygon points="60,32 64,60 56,60" fill={C.mustard300} />
        <polygon points="60,88 64,60 56,60" fill={C.mustard300} />
        <polygon points="32,60 60,56 60,64" fill={C.mustard300} />
        <polygon points="88,60 60,56 60,64" fill={C.mustard300} />
      </g>
      <polygon points="60,18 66,60 54,60" fill={C.terracotta} />
      <polygon points="60,102 66,60 54,60" fill={C.sage700} />
      <polygon points="18,60 60,54 60,66" fill={C.sage500} />
      <polygon points="102,60 60,54 60,66" fill={C.sage500} />
      <circle cx="60" cy="60" r="4" fill={C.paper} stroke={C.sage700} strokeWidth="1.2" />
      <g fontFamily="Courier Prime, monospace" fontWeight="700" fontSize="10" fill={C.sage900} textAnchor="middle">
        <text x="60" y="13">N</text>
        <text x="60" y="115">S</text>
        <text x="111" y="64">E</text>
        <text x="9" y="64">W</text>
      </g>
    </svg>
  )
}

// A wobbly contour line around (0, 0); reused at several scales to look like a topo map
const CONTOUR = 'M-110-5C-105-60-40-95 15-85 70-75 115-40 100 15 88 60 40 95-15 85-70 75-115 45-110-5Z'

function ContourSet({ x, y, scales, turn = 8 }) {
  return (
    <g transform={`translate(${x} ${y})`}>
      {scales.map((s, i) => (
        <path
          key={s}
          d={CONTOUR}
          transform={`rotate(${i * turn}) scale(${s})`}
          vectorEffect="non-scaling-stroke"
        />
      ))}
    </g>
  )
}

function Pin({ x, y }) {
  return (
    <g transform={`translate(${x} ${y})`}>
      <path d="M0-26C-8-26-12-20-12-14c0 8 12 20 12 20s12-12 12-20c0-6-4-12-12-12Z" fill={C.terracotta} />
      <circle cx="0" cy="-14" r="4" fill={C.paper} />
    </g>
  )
}

// Fixed full-page backdrop: graticule, topo contours, and a dashed travel route with pins and a plane
export function MapBackdrop() {
  return (
    <svg className="map-backdrop" viewBox="0 0 1440 900" preserveAspectRatio="xMidYMid slice" aria-hidden="true">
      <g stroke={C.sage500} strokeWidth="1" strokeDasharray="1 7" opacity="0.5">
        {[240, 480, 720, 960, 1200].map((x) => <line key={x} x1={x} y1="0" x2={x} y2="900" />)}
        {[180, 360, 540, 720].map((y) => <line key={y} x1="0" y1={y} x2="1440" y2={y} />)}
      </g>
      <g fill="none" stroke={C.sage500} strokeWidth="1.2" opacity="0.45">
        <ContourSet x={150} y={720} scales={[0.3, 0.55, 0.8, 1.05, 1.3, 1.6]} />
        <ContourSet x={1310} y={170} scales={[0.25, 0.5, 0.75, 1, 1.25]} turn={-10} />
        <ContourSet x={1250} y={800} scales={[0.2, 0.4, 0.6]} turn={14} />
      </g>
      <path
        d="M70 190C380 60 520 420 760 360S1150 520 1360 760"
        fill="none"
        stroke={C.terracotta}
        strokeWidth="2.5"
        strokeLinecap="round"
        strokeDasharray="2 12"
        opacity="0.6"
      />
      <g opacity="0.75">
        <Pin x={760} y={360} />
        <Pin x={1360} y={760} />
        <path d="M-16-9 16 0-16 9-9 0Z" transform="translate(1071 447) rotate(40)" fill={C.terracotta} />
      </g>
    </svg>
  )
}

// Dashed "flight path" divider under the header
export function RouteLine() {
  return (
    <div className="route-line" aria-hidden="true">
      <svg viewBox="-12 -26 24 34" className="route-pin">
        <path d="M0-26C-8-26-12-20-12-14c0 8 12 20 12 20s12-12 12-20c0-6-4-12-12-12Z" fill={C.terracotta} />
        <circle cx="0" cy="-14" r="4" fill={C.paper} />
      </svg>
      <span className="route-dash" />
      <svg viewBox="-18 -10 36 20" className="route-plane">
        <path d="M-16-9 16 0-16 9-9 0Z" fill={C.terracotta} />
      </svg>
    </div>
  )
}

// Wide scenes for the trip stamps, drawn in a 120 x 64 box
const TRIP_SCENES = [
  <>
    <rect width="120" height="64" fill={C.peach} />
    <circle cx="88" cy="18" r="10" fill={C.mustard500} />
    <polygon points="0,52 30,16 48,38 66,20 104,52 120,44 120,64 0,64" fill={C.sage700} />
    <polygon points="30,16 23,25 29,23 33,27 38,22" fill={C.paper} />
    <polygon points="66,20 60,27 65,25 69,29 73,26" fill={C.paper} />
    <path d="M0 56q30-10 60-3t60-4v15H0Z" fill={C.sage500} />
  </>,
  <>
    <rect width="120" height="64" fill={C.sage100} />
    <ellipse cx="24" cy="20" rx="14" ry="4" fill={C.paper} />
    <ellipse cx="98" cy="42" rx="13" ry="3.5" fill={C.paper} />
    <path d="M60 7C49 7 44 14 44 21c0 8 10 13 13 19h6c3-6 13-11 13-19 0-7-5-14-16-14Z" fill={C.blush} />
    <path d="M60 7c-4 6-5 26-3 33h6c2-7 1-27-3-33Z" fill={C.mustard300} />
    <path d="M57 40l.5 6M63 40l-.5 6" stroke={C.ink} strokeWidth="0.8" />
    <rect x="56.5" y="46" width="7" height="6" rx="1" fill={C.terracotta} />
  </>,
  <>
    <rect width="120" height="64" fill={C.sage300} />
    <ellipse cx="26" cy="16" rx="15" ry="4" fill={C.paper} />
    <ellipse cx="96" cy="50" rx="16" ry="4" fill={C.paper} />
    <path d="M8 54c22-2 34-14 54-20" stroke={C.paper} strokeWidth="1.5" strokeDasharray="3 3.5" fill="none" />
    <path d="M62 30l40-17-13 32-8-11Z" fill={C.paper} stroke={C.terracotta} strokeWidth="1.4" strokeLinejoin="round" />
    <path d="M81 34l21-21" stroke={C.terracotta} strokeWidth="1.4" />
  </>,
  <>
    <rect width="120" height="64" fill={C.sand} />
    <circle cx="28" cy="20" r="10" fill={C.blush} />
    <path d="M6 64V40h14v-8h12v12h10V22h14v14h10V28h6l6-12 6 12h6v18h12v-8h12v26Z" fill={C.terracotta} />
    <path d="M42 28h4v4h-4zm8 0h4v4h-4zm-8 9h4v4h-4zm8 0h4v4h-4zm-8 9h4v4h-4zm8 0h4v4h-4zm26-10h4v4h-4zm8 0h4v4h-4zm-8 9h4v4h-4zm8 0h4v4h-4z" fill={C.sand} />
  </>,
  <>
    <rect width="120" height="64" fill={C.mustard300} />
    <circle cx="92" cy="18" r="10" fill={C.paper} />
    <path d="M58 8v32H34Z" fill={C.paper} />
    <path d="M62 14v26h18Z" fill={C.peach} />
    <path d="M32 43h52l-7 9H40Z" fill={C.terracotta} />
    <path d="M0 50q10-5 20 0t20 0 20 0 20 0 20 0 20 0v14H0Z" fill={C.sage500} />
    <path d="M0 57q10-5 20 0t20 0 20 0 20 0 20 0 20 0v7H0Z" fill={C.sage700} />
  </>,
]

// The scene is picked from the destination's id, so a city added later still gets artwork
export function TripScene({ destinationId }) {
  return (
    <svg className="trip-scene" viewBox="0 0 120 64" preserveAspectRatio="xMidYMid slice" aria-hidden="true">
      {TRIP_SCENES[destinationId % TRIP_SCENES.length]}
    </svg>
  )
}
