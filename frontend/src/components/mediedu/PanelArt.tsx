import type { ReactElement } from "react";

type Scene = () => ReactElement;

const skin = "#F0C9B0";
const hair = "#3C342F";
const blush = "#E7A598";
const teal = "#0F6E6B";
const ink = "#24312F";

function Face({ blushOn = false }: { blushOn?: boolean }) {
  return (
    <g>
      <circle cx="78" cy="108" r="46" fill={skin} />
      <path d="M40 96 Q78 48 116 96 Q100 70 78 68 Q56 70 40 96" fill={hair} />
      <circle cx="62" cy="108" r="3" fill={ink} />
      <circle cx="94" cy="108" r="3" fill={ink} />
      <path d="M68 124 Q78 130 88 124" fill="none" stroke={ink} strokeWidth="2" />
      {blushOn ? (
        <g>
          <ellipse cx="56" cy="118" rx="10" ry="6" fill={blush} opacity="0.85" />
          <ellipse cx="100" cy="118" rx="10" ry="6" fill={blush} opacity="0.85" />
        </g>
      ) : null}
    </g>
  );
}

const scenes: Record<string, Scene> = {
  "bottles-aside": () => (
    <g>
      <Face blushOn />
      <g transform="translate(128,78)">
        <rect x="0" y="18" width="16" height="36" rx="4" fill="#D5E4E2" />
        <rect x="20" y="8" width="14" height="46" rx="4" fill="#E7D7A8" />
        <rect x="38" y="24" width="18" height="30" rx="4" fill="#C9D7E8" />
      </g>
    </g>
  ),
  "wash-face": () => (
    <g>
      <rect x="36" y="150" width="128" height="16" rx="3" fill="#D9E2E4" />
      <Face />
      <path d="M48 78 Q40 110 52 132" fill="none" stroke="#9EC4D4" strokeWidth="3" />
      <path d="M108 76 Q118 112 104 134" fill="none" stroke="#9EC4D4" strokeWidth="3" />
    </g>
  ),
  "no-new-jar": () => (
    <g>
      <Face />
      <g transform="translate(132,96)">
        <rect x="4" y="0" width="28" height="8" rx="2" fill={teal} />
        <rect x="0" y="8" width="36" height="40" rx="6" fill="#E4EFEA" stroke={teal} />
      </g>
    </g>
  ),
  "hat-shade": () => (
    <g>
      <ellipse cx="100" cy="168" rx="70" ry="10" fill="#E7E1D4" />
      <circle cx="100" cy="112" r="40" fill={skin} />
      <ellipse cx="100" cy="78" rx="52" ry="10" fill={teal} />
      <path d="M62 78 Q100 40 138 78" fill={teal} />
      <circle cx="86" cy="112" r="3" fill={ink} />
      <circle cx="114" cy="112" r="3" fill={ink} />
    </g>
  ),
  "iodine-aside": () => (
    <g>
      <rect x="28" y="78" width="110" height="36" rx="18" fill={skin} />
      <ellipse cx="70" cy="96" rx="10" ry="6" fill={blush} />
      <g transform="translate(146,70)">
        <rect x="6" y="0" width="16" height="8" rx="2" fill="#5C4632" />
        <rect x="0" y="8" width="28" height="40" rx="6" fill="#8C5A2A" />
      </g>
    </g>
  ),
  "pp-cloth": () => (
    <g>
      <rect x="24" y="100" width="100" height="28" rx="14" fill={skin} />
      <ellipse cx="150" cy="128" rx="28" ry="14" fill="#E4DDF3" stroke="#8E7BB5" />
      <ellipse cx="150" cy="124" rx="18" ry="8" fill="#C9BBE8" />
      <rect x="78" y="86" width="36" height="22" rx="4" fill="#E7E4F4" />
    </g>
  ),
  "calm-dressing": () => (
    <g>
      <rect x="30" y="92" width="140" height="32" rx="16" fill={skin} />
      <rect x="72" y="86" width="52" height="44" rx="8" fill="#E7D3A8" opacity="0.95" />
    </g>
  ),
  "closed-skin": () => (
    <g>
      <rect x="24" y="96" width="120" height="30" rx="15" fill={skin} />
      <rect x="150" y="88" width="28" height="36" rx="3" fill="#EFEAE0" stroke="#C8C0B0" />
    </g>
  ),
  "worried-tube": () => (
    <g>
      <Face />
      <g transform="translate(130,100) rotate(-20)">
        <rect x="0" y="8" width="40" height="16" rx="8" fill="#F4F7F5" stroke={teal} />
        <rect x="36" y="10" width="10" height="12" fill={teal} />
      </g>
    </g>
  ),
  "three-tablets": () => (
    <g>
      <circle cx="48" cy="110" r="10" fill="#F7F7F7" stroke={ink} />
      <circle cx="74" cy="110" r="10" fill="#F7F7F7" stroke={ink} />
      <circle cx="100" cy="110" r="10" fill="#F7F7F7" stroke={ink} />
      {Array.from({ length: 8 }).map((_, i) => (
        <circle key={i} cx={132 + (i % 4) * 14} cy={96 + Math.floor(i / 4) * 16} r="6" fill="#F7F7F7" stroke={ink} />
      ))}
    </g>
  ),
  "thin-layer": () => (
    <g>
      <rect x="20" y="110" width="130" height="26" rx="13" fill={skin} />
      <ellipse cx="78" cy="116" rx="16" ry="5" fill="#F7F4EE" opacity="0.9" />
      <rect x="150" y="78" width="14" height="40" rx="6" fill="#F4F7F5" stroke={teal} />
    </g>
  ),
  "long-vs-short": () => (
    <g>
      <circle cx="40" cy="80" r="6" fill={teal} />
      <circle cx="58" cy="80" r="6" fill={teal} />
      <circle cx="76" cy="80" r="6" fill={teal} />
      {Array.from({ length: 10 }).map((_, i) => (
        <circle key={i} cx={36 + i * 14} cy="130" r="5" fill="#C4B59A" />
      ))}
    </g>
  ),
};

export function PanelArt({ id }: { id: string }) {
  const Scene = scenes[id];
  return (
    <svg viewBox="0 0 200 200" className="h-full w-full" aria-hidden>
      <rect width="200" height="200" fill="#F6F1E8" />
      {Scene ? <Scene /> : null}
    </svg>
  );
}
