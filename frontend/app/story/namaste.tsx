/** A brass welcome plaque: folded hands before a quiet face. Drawn here, so it stays sharp at any size. */
const LINE = "#5c380c";

const flower = (x: number, y: number, r: number) => (
  <g>
    {[0, 90, 180, 270].map(turn => <circle key={turn} cx={x} cy={y - r} r={r * 0.82} transform={`rotate(${turn} ${x} ${y})`} />)}
    <circle cx={x} cy={y} r={r * 0.55} fill={LINE} stroke="none" />
  </g>
);

/** One side of the plaque; the other is its mirror image. */
const Half = () => (
  <g>
    {/* hair, combed away from the parting */}
    <path d="M150 62C102 62 72 100 68 160C66 186 70 204 76 214C82 160 104 118 150 100Z" fill="url(#brass-low)" />
    {[0, 1, 2, 3, 4, 5, 6].map(i => (
      <path key={i} fill="none" strokeWidth="1.3"
        d={`M149 ${66 + i * 5}C${122 - i * 4} ${66 + i * 6} ${82 - i} ${98 + i * 9} ${71 + i * 0.8} ${158 + i * 8}`} />
    ))}
    {/* brow and a closed eye with a long tail */}
    <path d="M86 164Q108 146 137 156" fill="none" strokeWidth="3" />
    <path d="M82 184Q107 168 136 182Q110 196 90 186L78 179" fill="none" strokeWidth="2.6" />
    <path d="M90 184Q112 188 134 182" fill="none" strokeWidth="1.4" />
    {/* earring */}
    <circle cx="73" cy="224" r="11" fill="url(#brass)" />
    <circle cx="73" cy="224" r="4" fill={LINE} />
    <g fill="url(#brass)">{flower(73, 254, 10)}</g>
    <circle cx="73" cy="279" r="5" fill="url(#brass)" />
    {/* forearm, running down and out from the joined hands */}
    <path d="M150 292C146 318 128 334 108 352L86 372L56 340C82 322 112 296 126 262Z" fill="url(#brass)" />
    {/* bangles */}
    {[0, 1, 2, 3].map(i => (
      <g key={i} transform={`translate(${91 - i * 10} ${357 - i * 0.5 - i * 6}) rotate(47)`}>
        <rect x="-27" y="-5" width="54" height="10" rx="5" fill="url(#brass)" />
        <path d="M-22 0H22" strokeWidth="2.4" strokeDasharray="1.5 4" fill="none" />
      </g>
    ))}
    {/* the hand */}
    <path d="M150 140C144 140 141 147 140 158C138 185 132 206 126 228C120 250 122 274 132 292L150 300Z" fill="url(#brass)" />
    <path d="M148 150C146 185 141 215 138 236M143 176C139 200 134 220 131 236M132 246C136 262 140 276 148 286" fill="none" strokeWidth="1.5" />
  </g>
);

export function Namaste({ className }: { className: string }) {
  return (
    <svg className={className} viewBox="0 0 300 440" stroke={LINE} strokeWidth="1.8" strokeLinejoin="round" strokeLinecap="round">
      <defs>
        <linearGradient id="brass" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0" stopColor="#ffe6a3" />
          <stop offset="0.45" stopColor="#d29c3c" />
          <stop offset="0.75" stopColor="#a9741f" />
          <stop offset="1" stopColor="#e2b65c" />
        </linearGradient>
        <linearGradient id="brass-low" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stopColor="#b98528" />
          <stop offset="1" stopColor="#7d5314" />
        </linearGradient>
        <pattern id="beaten" width="9" height="9" patternUnits="userSpaceOnUse">
          <rect width="9" height="9" fill="#a87524" stroke="none" />
          <circle cx="2.5" cy="2.5" r="1.8" fill="#e3ba60" stroke="none" />
          <circle cx="7" cy="7" r="1.8" fill="#70480f" stroke="none" />
        </pattern>
      </defs>

      {/* the loop it hangs from */}
      <circle cx="150" cy="16" r="10" fill="none" stroke="url(#brass)" strokeWidth="6" />
      <path d="M150 24C136 28 122 30 118 46Q134 40 150 50Q166 40 182 46C178 30 164 28 150 24Z" fill="url(#brass)" />

      {/* beaten backing with a raised rim */}
      <path id="back" d="M150 38C86 38 46 88 46 168C46 232 36 262 48 292C58 316 78 318 70 340L30 404H270L230 340C222 318 242 316 252 292C264 262 254 232 254 168C254 88 214 38 150 38Z" fill="url(#beaten)" stroke="url(#brass)" strokeWidth="9" />

      {/* the face */}
      <path d="M150 62C100 62 70 104 70 170C70 238 108 300 150 306C192 300 230 238 230 170C230 104 200 62 150 62Z" fill="url(#brass)" />

      <Half />
      <g transform="matrix(-1 0 0 1 300 0)"><Half /></g>

      {/* parting, seam of the hands, bindi */}
      <path d="M150 64V100" fill="none" strokeWidth="2.6" />
      <path d="M150 140V298" fill="none" strokeWidth="2.2" />
      <g fill="url(#brass)">{flower(150, 126, 6)}</g>

      {/* the base */}
      <rect x="34" y="384" width="232" height="46" rx="10" fill="url(#brass)" />
      <rect x="41" y="390" width="218" height="34" rx="6" fill="none" />
      <text x="150" y="416" textAnchor="middle" fontSize="28" fill={LINE} stroke="none" style={{ fontFamily: "var(--display), serif", letterSpacing: "0.04em" }}>Welcome</text>
      <g fill="url(#brass)">{flower(61, 407, 5)}{flower(239, 407, 5)}</g>
    </svg>
  );
}
