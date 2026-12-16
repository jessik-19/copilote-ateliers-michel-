import { PRODUCTS } from '../data/products.js'
import './ProductSketch.css'

const FRAME_COLORS = { wood: '#d9ab6c', pvc: '#fff', alu: '#59636a' }
const GLASS = '#dcedf3'
const SHELF = '#f6e7cf'

// Rectangle du croquis : position, taille et couleur de remplissage.
function Box({ x, y, width, height, fill }) {
  return <rect x={x} y={y} width={width} height={height} fill={fill} />
}

// Traits en pointillés : leur sommet indique le côté de la poignée.
function OpeningLines({ d }) {
  return <path d={d} strokeDasharray="3 2.5" />
}

function DoubleWindow({ frame }) {
  return (
    <>
      <Box x={6} y={8} width={52} height={48} fill={frame} />
      <Box x={10} y={12} width={20} height={40} fill={GLASS} />
      <Box x={34} y={12} width={20} height={40} fill={GLASS} />
      <OpeningLines d="M10 12l20 20-20 20M54 12L34 32l20 20" />
    </>
  )
}

function SingleWindow({ frame, canTilt = false }) {
  return (
    <>
      <Box x={12} y={6} width={40} height={52} fill={frame} />
      <Box x={17} y={11} width={30} height={42} fill={GLASS} />
      <OpeningLines d="M17 11l30 21-30 21" />
      {canTilt && <OpeningLines d="M17 53l15-42 15 42" />}
    </>
  )
}

function SlidingDoor({ frame }) {
  return (
    <>
      <Box x={2} y={10} width={60} height={44} fill={frame} />
      <Box x={6} y={14} width={25} height={36} fill={GLASS} />
      <Box x={33} y={14} width={25} height={36} fill={GLASS} />
      <path d="M11 32h14M21 28l4 4-4 4M53 32H39M43 28l-4 4 4 4" />
    </>
  )
}

function PocketDoor({ frame }) {
  return (
    <>
      <OpeningLines d="M32 6h28v52H32" />
      <Box x={4} y={6} width={30} height={52} fill={frame} />
      <Box x={8} y={10} width={22} height={44} fill={GLASS} />
      <path d="M13 32h13M22 28l4 4-4 4" />
    </>
  )
}

function FrenchDoor({ frame }) {
  return (
    <>
      <Box x={12} y={3} width={40} height={58} fill={frame} />
      {[15, 33].map((x) => (
        <g key={x}>
          <Box x={x} y={6} width={16} height={36} fill={GLASS} />
          <Box x={x} y={45} width={16} height={13} fill={frame} />
        </g>
      ))}
      <OpeningLines d="M15 6l16 18-16 18M49 6L33 24l16 18" />
    </>
  )
}

function GlazedDoor({ frame }) {
  return (
    <>
      <Box x={16} y={3} width={32} height={58} fill={frame} />
      <Box x={22} y={9} width={8} height={46} fill={GLASS} />
      <circle cx="43" cy="33" r="2" fill="#fff" />
    </>
  )
}

function PanelledDoor({ frame }) {
  return (
    <>
      <Box x={16} y={3} width={32} height={58} fill={frame} />
      <Box x={21} y={8} width={10} height={22} fill={frame} />
      <Box x={33} y={8} width={10} height={22} fill={frame} />
      <Box x={21} y={35} width={22} height={21} fill={frame} />
      <circle cx="45.5" cy="33" r="1.5" fill="currentColor" />
    </>
  )
}

function RollerShutter({ frame }) {
  return (
    <>
      <Box x={8} y={4} width={48} height={10} fill={frame} />
      <Box x={11} y={14} width={42} height={44} fill="#eceeee" />
      <path d="M11 20h42M11 26h42M11 32h42M11 38h42M11 44h42M11 50h42" />
    </>
  )
}

function Wardrobe({ frame }) {
  return (
    <>
      <Box x={4} y={6} width={56} height={52} fill={frame} />
      <Box x={8} y={10} width={22} height={44} fill={SHELF} />
      <path d="M8 17h22M12 17v20h5V17M20 17v26h5V17" />
      <Box x={34} y={10} width={22} height={12} fill={SHELF} />
      <Box x={34} y={26} width={22} height={12} fill={SHELF} />
      <Box x={34} y={42} width={22} height={12} fill={frame} />
      <path d="M42 48h6" />
    </>
  )
}

function Bookcase({ frame }) {
  return (
    <>
      <Box x={4} y={6} width={56} height={52} fill={frame} />
      {[10, 26, 42].map((y) =>
        [7, 25, 43].map((x) => (
          <Box key={`${x}-${y}`} x={x} y={y} width={14} height={12} fill={SHELF} />
        )),
      )}
      <path d="M10 22v-8M13 22v-9M28 38v-9M31 38v-7M46 22v-8M49 22v-7M10 54v-9" />
    </>
  )
}

const SHAPES = {
  'double-window': DoubleWindow,
  'single-window': SingleWindow,
  'tilt-window': (props) => <SingleWindow {...props} canTilt />,
  'sliding-door': SlidingDoor,
  'pocket-door': PocketDoor,
  'french-door': FrenchDoor,
  'glazed-door': GlazedDoor,
  'panelled-door': PanelledDoor,
  'roller-shutter': RollerShutter,
  wardrobe: Wardrobe,
  bookcase: Bookcase,
}

// Croquis indicatif du type de produit : il ne représente pas ses dimensions.
// Sans produit choisi, ou si la référence est inconnue, on affiche un cadre vide.
function ProductSketch({ productRef }) {
  const product = PRODUCTS.find((item) => item.ref === productRef)
  const Shape = SHAPES[product?.shape]
  return (
    <svg
      className={`product-sketch ${product?.material === 'wood' ? 'product-sketch-wood' : ''}`}
      viewBox="0 0 64 64"
      aria-hidden="true"
    >
      {Shape ? (
        <Shape frame={FRAME_COLORS[product.material]} />
      ) : (
        <path d="M6 6h52v52H6z" strokeDasharray="4 4" />
      )}
    </svg>
  )
}

export default ProductSketch
