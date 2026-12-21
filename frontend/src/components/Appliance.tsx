import { useId, type ReactNode } from "react";
import { DeviceIcon } from "@/components/icons";

type Art = { p: string; code?: string | null };
const url = (p: string, id: string) => `url(#${p}${id})`;

/** Drawn appliances: one light from the upper left, a contact shadow, and a display that shows the user's own error code.
 *  They are generic on purpose: no brand, and no part is pointed out, because the API does not say where a part is. */
function Display({ x, y, w = 56, h = 25, code }: { x: number; y: number; w?: number; h?: number; code?: string | null }) {
  return (
    <g>
      <rect x={x} y={y} width={w} height={h} rx="7" fill="#07282c" />
      <rect x={x + 0.75} y={y + 0.75} width={w - 1.5} height={h - 1.5} rx="6.3" fill="none" stroke="#fff" strokeOpacity=".12" strokeWidth="1.5" />
      {code ? (
        <text x={x + w / 2} y={y + h / 2 + 5.6} textAnchor="middle" fontSize={code.length > 4 ? 11.5 : 16} letterSpacing="1" fill="#74f0df" style={{ fontFamily: "var(--mono)", fontWeight: 500 }}>
          {code}
        </text>
      ) : (
        <g fill="#74f0df">
          <circle cx={x + w / 2 - 8} cy={y + h / 2} r="1.9" opacity=".9" />
          <circle cx={x + w / 2} cy={y + h / 2} r="1.9" opacity=".55" />
          <circle cx={x + w / 2 + 8} cy={y + h / 2} r="1.9" opacity=".3" />
        </g>
      )}
    </g>
  );
}

const Defs = ({ p }: { p: string }) => (
  <defs>
    <linearGradient id={`${p}body`} x1="0" y1="0" x2=".25" y2="1">
      <stop offset="0" stopColor="#ffffff" />
      <stop offset=".55" stopColor="#f3f7f8" />
      <stop offset="1" stopColor="#d9e4e6" />
    </linearGradient>
    <linearGradient id={`${p}side`} x1="0" x2="1">
      <stop offset="0" stopColor="#fff" stopOpacity=".5" />
      <stop offset=".06" stopColor="#fff" stopOpacity="0" />
      <stop offset=".82" stopColor="#14444c" stopOpacity="0" />
      <stop offset="1" stopColor="#14444c" stopOpacity=".17" />
    </linearGradient>
    <linearGradient id={`${p}chrome`} x1="0" y1="0" x2="1" y2="1">
      <stop offset="0" stopColor="#ffffff" />
      <stop offset=".38" stopColor="#c7d4d7" />
      <stop offset=".6" stopColor="#f2f6f7" />
      <stop offset="1" stopColor="#93a8ad" />
    </linearGradient>
    <linearGradient id={`${p}steel`} x1="0" x2="1">
      <stop offset="0" stopColor="#c3cfd3" />
      <stop offset=".12" stopColor="#eef3f4" />
      <stop offset=".6" stopColor="#dde5e8" />
      <stop offset="1" stopColor="#a9b8bd" />
    </linearGradient>
    <radialGradient id={`${p}glass`} cx=".36" cy=".28" r=".85">
      <stop offset="0" stopColor="#4aa3a8" />
      <stop offset=".5" stopColor="#17626a" />
      <stop offset="1" stopColor="#062f35" />
    </radialGradient>
    <radialGradient id={`${p}ground`}>
      <stop offset="0" stopColor="#0c3238" stopOpacity=".34" />
      <stop offset=".6" stopColor="#0c3238" stopOpacity=".12" />
      <stop offset="1" stopColor="#0c3238" stopOpacity="0" />
    </radialGradient>
    <linearGradient id={`${p}water`} x1="0" y1="0" x2="0" y2="1">
      <stop offset="0" stopColor="#8fe3e0" stopOpacity=".75" />
      <stop offset="1" stopColor="#1f8b93" stopOpacity=".72" />
    </linearGradient>
    <linearGradient id={`${p}air`} x1="0" y1="0" x2="0" y2="1">
      <stop offset="0" stopColor="#5aa7dd" stopOpacity=".75" />
      <stop offset="1" stopColor="#5aa7dd" stopOpacity="0" />
    </linearGradient>
    <linearGradient id={`${p}sky`} x1="0" y1="0" x2="1" y2="1">
      <stop offset="0" stopColor="#ffd9a8" />
      <stop offset=".45" stopColor="#f0a08d" />
      <stop offset="1" stopColor="#6a6fb5" />
    </linearGradient>
  </defs>
);
const Ground = ({ p, y = 225, rx = 96 }: { p: string; y?: number; rx?: number }) => <ellipse cx="120" cy={y} rx={rx} ry="9" fill={url(p, "ground")} />;

const Washer = ({ p, code }: Art) => (
  <>
    <Ground p={p} />
    <rect x="46" y="214" width="24" height="9" rx="3" fill="#33474c" />
    <rect x="170" y="214" width="24" height="9" rx="3" fill="#33474c" />
    <rect x="30" y="14" width="180" height="204" rx="17" fill={url(p, "body")} />
    <path d="M30 31a17 17 0 0 1 17-17h146a17 17 0 0 1 17 17v29H30z" fill="#fff" opacity=".75" />
    <path d="M30 60h180" stroke="#9fb4b9" strokeOpacity=".7" />
    <path d="M30 61.3h180" stroke="#fff" />
    <rect x="42" y="25" width="54" height="25" rx="7" fill="#eef3f4" stroke="#b9c8cc" />
    <path d="M55 43.5h28" stroke="#91a5aa" strokeWidth="3" strokeLinecap="round" />
    <Display x={105} y={25} code={code} />
    <circle cx="186" cy="38" r="13.5" fill="#0c3238" opacity=".12" />
    <circle cx="185" cy="37" r="12.5" fill={url(p, "chrome")} stroke="#92a7ac" strokeWidth=".8" />
    <path d="M185 28.5v6" stroke="#0e6b74" strokeWidth="2.6" strokeLinecap="round" />
    <circle cx="121.5" cy="139.5" r="67" fill="#0c3238" opacity=".1" />
    <circle cx="120" cy="137" r="66" fill={url(p, "chrome")} />
    <circle cx="120" cy="137" r="65.4" fill="none" stroke="#7f979c" strokeOpacity=".5" />
    <circle cx="120" cy="137" r="54" fill="#0a272c" />
    <circle cx="120" cy="137" r="50" fill={url(p, "glass")} />
    <clipPath id={`${p}drum`}>
      <circle cx="120" cy="137" r="50" />
    </clipPath>
    <g clipPath={url(p, "drum")}>
      <g fill="#bfeeea" opacity=".28">
        {[-32, -16, 0, 16, 32].flatMap((dx) => [-30, -15].map((dy) => <circle key={`${dx}${dy}`} cx={120 + dx + (dy === -15 ? 8 : 0)} cy={137 + dy} r="2" />))}
      </g>
      <path d="M78 158c6-20 26-25 38-15 8 6 6 22-4 30-14 11-37 5-34-15z" fill="#f2a58f" />
      <path d="M112 164c4-19 24-25 37-14 11 9 8 26-6 32-15 6-34-2-31-18z" fill="#f7e3b8" />
      <path d="M96 172c8-10 24-9 32 0 5 6 2 18-8 20-15 4-31-9-24-20z" fill="#9fc6ea" />
      <path d="M62 150c10-7 20-7 30 0s20 7 30 0 20-7 30 0 20 7 30 0v44H62z" fill={url(p, "water")} />
      <path d="M62 150c10-7 20-7 30 0s20 7 30 0 20-7 30 0 20 7 30 0" fill="none" stroke="#dffbf8" strokeOpacity=".8" strokeWidth="1.6" />
      <g fill="#fff" fillOpacity=".65">
        <circle cx="98" cy="163" r="3" />
        <circle cx="141" cy="170" r="2.2" />
        <circle cx="128" cy="160" r="1.6" />
      </g>
    </g>
    <path d="M84 118a42 42 0 0 1 28-23" fill="none" stroke="#fff" strokeOpacity=".7" strokeWidth="6" strokeLinecap="round" />
    <path d="M79.5 131.5a42 42 0 0 1 .8-3.2" fill="none" stroke="#fff" strokeOpacity=".6" strokeWidth="6" strokeLinecap="round" />
    <rect x="173" y="122" width="11" height="30" rx="5.5" fill="#f8fbfb" stroke="#8fa5aa" strokeWidth=".9" />
    <rect x="43" y="196" width="34" height="13" rx="4" fill="none" stroke="#a9bbbf" strokeWidth="1.2" />
    <path d="M55 202.5h10" stroke="#a9bbbf" strokeWidth="1.6" strokeLinecap="round" />
    <rect x="30" y="14" width="180" height="204" rx="17" fill={url(p, "side")} />
    <rect x="30.5" y="14.5" width="179" height="203" rx="16.5" fill="none" stroke="#8ba2a7" strokeOpacity=".45" />
  </>
);

const AirConditioner = ({ p, code }: Art) => (
  <>
    <rect x="22" y="74" width="200" height="84" rx="22" fill="#0c3238" opacity=".1" />
    <g fill="none" stroke={url(p, "air")} strokeWidth="5" strokeLinecap="round">
      <path d="M62 164c-7 14 8 22 0 40" />
      <path d="M100 166c-7 16 8 26 0 48" />
      <path d="M140 166c7 16-8 26 0 48" />
      <path d="M178 164c7 14-8 22 0 40" />
    </g>
    <rect x="10" y="56" width="220" height="92" rx="24" fill={url(p, "body")} />
    <path d="M36 68h168M44 74.5h152" stroke="#b4c5c9" strokeWidth="2" strokeLinecap="round" opacity=".75" />
    <path d="M10 118h220v6a24 24 0 0 1-24 24H34a24 24 0 0 1-24-24z" fill="#e3ebed" />
    <path d="M10.5 118h219" stroke="#a4b7bc" strokeOpacity=".8" />
    <path d="M32 129h176a5 5 0 0 1 0 12H32a5 5 0 0 1 0-12z" fill="#0a2f35" />
    <path d="M36 133.5h168" stroke="#4d777e" strokeWidth="1.4" />
    <path d="M30 138l4-3h172l4 3-3 7H33z" fill={url(p, "chrome")} stroke="#8fa5aa" strokeWidth=".7" />
    <Display x={156} y={84} code={code} />
    <circle cx="34" cy="97" r="3" fill="#2fbf9f" />
    <path d="M44 97h22" stroke="#a9bbbf" strokeWidth="3" strokeLinecap="round" />
    <rect x="10" y="56" width="220" height="92" rx="24" fill={url(p, "side")} />
    <rect x="10.5" y="56.5" width="219" height="91" rx="23.5" fill="none" stroke="#8ba2a7" strokeOpacity=".45" />
  </>
);

const Fridge = ({ p, code }: Art) => (
  <>
    <Ground p={p} rx={80} />
    <rect x="68" y="214" width="16" height="9" rx="3" fill="#33474c" />
    <rect x="156" y="214" width="16" height="9" rx="3" fill="#33474c" />
    <rect x="54" y="6" width="132" height="212" rx="16" fill="#6f858b" />
    <path d="M54 22A16 16 0 0 1 70 6h100a16 16 0 0 1 16 16v115H54z" fill={url(p, "steel")} />
    <path d="M54 141h132v61a16 16 0 0 1-16 16H70a16 16 0 0 1-16-16z" fill={url(p, "steel")} />
    <path d="M56 24A16 16 0 0 1 71 8h98" fill="none" stroke="#fff" strokeOpacity=".9" strokeWidth="1.6" strokeLinecap="round" />
    <path d="M54.5 142h131" stroke="#fff" strokeOpacity=".85" strokeWidth="1.4" />
    <path d="M112 6h34L96 137H66z" fill="#fff" opacity=".2" />
    <path d="M150 141h16l-29 77h-16z" fill="#fff" opacity=".14" />
    <g>
      <rect x="67.5" y="72" width="9" height="54" rx="4.5" fill="#0c3238" opacity=".18" />
      <rect x="65" y="70" width="9" height="54" rx="4.5" fill={url(p, "chrome")} stroke="#7f979c" strokeWidth=".8" />
      <rect x="67.5" y="153" width="9" height="34" rx="4.5" fill="#0c3238" opacity=".18" />
      <rect x="65" y="151" width="9" height="34" rx="4.5" fill={url(p, "chrome")} stroke="#7f979c" strokeWidth=".8" />
    </g>
    <Display x={104} y={36} w={60} h={27} code={code} />
    <rect x="124" y="82" width="38" height="28" rx="3" fill="#fffdf4" transform="rotate(4 143 96)" />
    <path d="M131 91.5l22 1.5M130.5 98l16 1.1" stroke="#b9ae8c" strokeWidth="2" strokeLinecap="round" />
    <circle cx="144" cy="82.5" r="3.6" fill="#e88b76" />
    <rect x="54.5" y="6.5" width="131" height="211" rx="15.5" fill="none" stroke="#6f858b" strokeOpacity=".55" />
  </>
);

const Television = ({ p, code }: Art) => (
  <>
    <Ground p={p} y={212} rx={84} />
    <path d="M104 178h32l5 24H99z" fill="#23363b" />
    <rect x="70" y="200" width="100" height="10" rx="5" fill="#33474c" />
    <path d="M75 201.5h90" stroke="#fff" strokeOpacity=".25" strokeWidth="1.2" strokeLinecap="round" />
    <rect x="6" y="42" width="228" height="140" rx="13" fill="#14252a" />
    <rect x="6.75" y="42.75" width="226.5" height="138.5" rx="12.25" fill="none" stroke="#fff" strokeOpacity=".22" strokeWidth="1.5" />
    <clipPath id={`${p}screen`}>
      <rect x="13" y="49" width="214" height="122" rx="7" />
    </clipPath>
    <g clipPath={url(p, "screen")}>
      <rect x="13" y="49" width="214" height="122" fill={url(p, "sky")} />
      <circle cx="78" cy="98" r="17" fill="#fff3d6" />
      <path d="M13 136l38-32 30 25 34-42 42 46 28-23 42 34v27H13z" fill="#5c5f9e" />
      <path d="M13 150c34-20 62-16 92-5s72 8 122-12v38H13z" fill="#34407c" />
      <path d="M13 162c44-12 96-10 134-3s56 2 80-5v17H13z" fill="#1d2855" />
      <path d="M150 49h52l-66 122H84z" fill="#fff" opacity=".1" />
      {code && <Display x={84} y={92} w={72} h={34} code={code} />}
    </g>
    <circle cx="220" cy="176.5" r="1.8" fill="#e8705f" />
  </>
);

const ART: Record<string, (a: Art) => ReactNode> = { washer: Washer, air_conditioner: AirConditioner, refrigerator: Fridge, television: Television };

export function Appliance({ category, code }: { category?: string | null; code?: string | null }) {
  const p = useId().replace(/[^\w]/g, "");
  const Draw = ART[category ?? ""];
  if (!Draw) return null;
  return (
    <svg className="appliance" viewBox="0 0 240 240" aria-hidden>
      <Defs p={p} />
      <Draw p={p} code={code} />
    </svg>
  );
}

/** The device on its own colour: a small tile in lists, a large plate in the case file. */
export function DeviceTile({ category, code, className = "" }: { category?: string | null; code?: string | null; className?: string }) {
  return (
    <span className={`device-tile ${className}`} data-device={category && ART[category] ? category : undefined}>
      {category && ART[category] ? <Appliance category={category} code={code} /> : <DeviceIcon category={category} size={22} strokeWidth={1.6} />}
    </span>
  );
}
