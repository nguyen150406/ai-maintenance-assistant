import { AirVent, Refrigerator, Tv, WashingMachine, Wrench, type LucideProps } from "lucide-react";

const DEVICE: Record<string, typeof Wrench> = {
  washer: WashingMachine,
  air_conditioner: AirVent,
  refrigerator: Refrigerator,
  television: Tv,
};

export function DeviceIcon({ category, ...props }: { category?: string | null } & LucideProps) {
  const Icon = DEVICE[category ?? ""] ?? Wrench;
  return <Icon aria-hidden size={18} strokeWidth={1.75} {...props} />;
}

/** The assistant's mark: a washing-machine drum. It turns while an answer is being prepared. */
export function Drum({ size = 28, spinning = false }: { size?: number; spinning?: boolean }) {
  return (
    <svg className={spinning ? "drum spinning" : "drum"} width={size} height={size} viewBox="0 0 32 32" aria-hidden>
      <circle cx="16" cy="16" r="15" className="drum-door" />
      <circle cx="16" cy="16" r="10.5" className="drum-glass" />
      <g className="drum-fins">
        <path d="M16 7.5v5M8.64 20.25l4.33-2.5M23.36 20.25l-4.33-2.5" />
      </g>
    </svg>
  );
}
