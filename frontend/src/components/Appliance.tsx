import type { ReactNode } from "react";

type Art = { code?: string | null };

/** Drawn appliances: an ink line over patches of colour that do not quite meet it, as in a printed manual, and a display
 *  that shows the user's own error code. Generic on purpose: no brand, and no part is pointed out, because the API does
 *  not say where a part is. The colours are the --d-* tokens. */
function Display({ x, y, w = 54, h = 25, code }: { x: number; y: number; w?: number; h?: number; code?: string | null }) {
  return (
    <g>
      <rect x={x} y={y} width={w} height={h} rx="5" fill="var(--d-screen)" />
      {code ? (
        <text x={x + w / 2} y={y + h / 2 + 5.6} textAnchor="middle" fontSize={code.length > 4 ? 11.5 : 16} letterSpacing="1" fill="var(--d-code)" style={{ fontFamily: "var(--mono)", fontWeight: 500 }}>
          {code}
        </text>
      ) : (
        <path d={`M${x + w / 2 - 9} ${y + h / 2}h.1m8.9 0h.1m8.9 0h.1`} stroke="var(--d-code)" strokeWidth="4" strokeLinecap="round" />
      )}
    </g>
  );
}

const Washer = ({ code }: Art) => (
  <>
    <path d="M22 219c62 5 140 4 198-1" className="d-soft" />
    <path d="M44 25c56-3 112-2 162 0 6 0 10 4 10 11 2 58 1 116 0 172 0 7-4 10-10 10-54 2-108 3-160 1-7 0-10-4-10-10-2-58-2-116-1-173 0-7 3-11 9-11z" fill="var(--d-body)" />
    <path d="M35 36c0-7 3-11 9-11 56-3 112-2 162 0 6 0 10 4 10 11l1 30c-60-2-122-2-182 0z" fill="var(--d-shade)" />
    <path d="M124 82c34-1 61 25 61 59s-26 61-60 61-60-27-60-61 25-58 59-59z" fill="var(--d-shade)" />
    <circle cx="119" cy="137" r="45" fill="var(--d-body)" />
    <path d="M75 141c9-8 19-8 29 0s20 8 30 0 20-7 30-1c0 25-20 43-45 43s-44-19-44-42z" fill="var(--d-sage)" />
    <path d="M84 146c-1-15 9-26 22-24 8 1 10 9 19 7 6-2 7-11 16-10 9 2 13 13 11 26-10-5-17-3-25 1-10 4-18 1-25-3-6-3-12-1-18 3z" fill="var(--d-clay)" />
    <g className="d-line">
      <path d="M42 15c52-2 104-2 156 0 7 0 11 4 11 11 2 60 2 118 0 176 0 7-4 11-11 11-52 2-104 2-156 0-7 0-11-4-11-11-2-58-2-116 0-176 0-7 4-11 11-11z" />
      <path d="M31 60c60-2 118-2 178 0" />
      <path d="M46 28h42v18H46z" />
      <circle cx="184" cy="37" r="11" fill="var(--d-clay)" />
      <path d="M184 37l4-7" />
      <path d="M119 76c34-1 62 26 62 61s-27 62-61 62-62-28-62-62 27-60 61-61z" />
      <circle cx="119" cy="137" r="45" />
      <path d="M75 143c9-8 19-8 29 0s20 8 30 0 20-7 30-1" />
      <path d="M96 137c3-6 7-8 12-7M133 134c2-4 5-6 8-6" />
      <path d="M88 114c4-7 9-11 16-14" />
      <path d="M99 163h.1M121 168h.1M139 160h.1" strokeWidth="4.5" />
      <path d="M50 214v7M190 214v7" />
    </g>
    <Display x={105} y={25} code={code} />
  </>
);

const AirConditioner = ({ code }: Art) => (
  <>
    <path d="M30 62c62-3 124-3 184 0 13 1 20 8 21 20 1 16 1 32 0 47-1 14-8 21-21 22-62 3-122 3-184 0-10-1-16-6-17-17-2-18-2-36 0-54 1-11 7-17 17-18z" fill="var(--d-body)" />
    <path d="M13 118c74-3 148-3 222 0 1 21-4 32-21 33-62 3-122 3-184 0-15-1-18-13-17-33z" fill="var(--d-shade)" />
    <g fill="none" stroke="var(--d-sage-2)" strokeWidth="7" strokeLinecap="round">
      <path d="M60 170c-8 14 9 21 1 37" />
      <path d="M99 172c-8 16 9 27 1 45" />
      <path d="M141 172c8 16-9 27-1 45" />
      <path d="M180 170c8 14-9 21-1 37" />
    </g>
    <g className="d-line">
      <path d="M28 55c62-3 122-3 184 0 13 1 19 7 20 19 1 17 1 33 0 50-1 13-7 20-20 21-62 3-122 3-184 0-13-1-19-8-20-21-1-17-1-33 0-50 1-12 7-18 20-19z" />
      <path d="M8 112c74-2 150-2 224 0" />
      <path d="M34 129c58-2 114-2 172 0" />
      <path d="M46 69c26-1 54-1 80-1" />
      <path d="M30 92h20" />
    </g>
    <Display x={160} y={76} code={code} />
  </>
);

const Fridge = ({ code }: Art) => (
  <>
    <path d="M40 220c52 5 116 5 164 0" className="d-soft" />
    <path d="M72 16c36-2 72-2 108 0 7 0 11 4 11 11 2 62 2 122 0 181 0 7-4 11-11 11-36 2-72 2-108 0-7 0-11-4-11-11-2-60-2-120 0-181 0-7 4-11 11-11z" fill="var(--d-body)" />
    <path d="M60 92c44-2 88-2 132 0v116c0 7-5 11-12 11-36 2-72 2-108 0-7 0-11-4-11-11z" fill="var(--d-sage)" />
    <path d="M118 112l34-3 3 26-34 3z" fill="var(--d-body)" />
    <g className="d-line">
      <path d="M66 8c36-2 72-2 108 0 7 0 11 4 11 11 2 62 2 124 0 183 0 7-4 11-11 11-36 2-72 2-108 0-7 0-11-4-11-11-2-60-2-122 0-183 0-7 4-11 11-11z" />
      <path d="M55 87c44-2 86-2 130 0" />
      <path d="M70 58v18M70 100v42" strokeWidth="6" />
      <path d="M113 107l34-3 3 27-34 3z" />
      <path d="M121 116l18-1.5M122 123.5l12-1" />
      <circle cx="130" cy="106" r="3.6" fill="var(--d-clay)" />
      <path d="M76 214v7M164 214v7" />
    </g>
    <Display x={104} y={28} w={60} h={27} code={code} />
  </>
);

const Television = ({ code }: Art) => (
  <>
    <path d="M52 213c44 4 98 4 140 0" className="d-soft" />
    <path d="M20 50c68-3 138-3 206 0 6 0 9 3 9 9 1 38 1 76 0 114 0 6-3 9-9 9-68 2-138 2-206 0-6 0-9-3-9-9-1-38-1-76 0-114 0-6 3-9 9-9z" fill="var(--d-shade)" />
    <path d="M21 56c66-2 132-2 198 0v114c-66 2-132 2-198 0z" fill="var(--d-body)" />
    <circle cx="82" cy="94" r="19" fill="var(--d-clay)" />
    <path d="M21 138c20-17 38-26 56-14 14 10 24 9 38-6 20-22 38-24 58-5 14 13 28 18 46 12v45c-66 2-132 2-198 0z" fill="var(--d-sage)" />
    <path d="M21 158c36-16 72-14 104-5 34 9 62 6 94-6v23c-66 2-132 2-198 0z" fill="var(--d-sage-2)" />
    <g className="d-line">
      <path d="M15 43c70-3 140-3 210 0 6 0 9 3 9 9 1 40 1 79 0 119 0 6-3 9-9 9-70 2-140 2-210 0-6 0-9-3-9-9-1-40-1-79 0-119 0-6 3-9 9-9z" />
      <path d="M21 56c66-2 132-2 198 0M21 56v114c66 2 132 2 198 0V56" />
      <path d="M108 182l-5 24M132 182l5 24M74 208c30-2 62-2 92 0" />
    </g>
    {code && <Display x={84} y={94} w={72} h={34} code={code} />}
  </>
);

const ART: Record<string, (a: Art) => ReactNode> = { washer: Washer, air_conditioner: AirConditioner, refrigerator: Fridge, television: Television };

export function Appliance({ category, code }: { category?: string | null; code?: string | null }) {
  const Draw = ART[category ?? ""];
  if (!Draw) return null;
  return (
    <svg className="appliance" viewBox="0 0 240 240" aria-hidden>
      <Draw code={code} />
    </svg>
  );
}

/** The drawn device on a plain plate. Nothing for a device we do not know or have no drawing of. */
export function DevicePlate({ category, code, className = "" }: { category?: string | null; code?: string | null; className?: string }) {
  if (!category || !ART[category]) return null;
  return (
    <span className={`device-plate ${className}`}>
      <Appliance category={category} code={code} />
    </span>
  );
}
