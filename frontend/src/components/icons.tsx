import {
  AirVent, Bot, Brush, Coffee, CookingPot, CupSoda, Drumstick, Droplet, Droplets, Fan, Filter, Flame, GlassWater, Heater, Lightbulb,
  Microwave, Refrigerator, Shirt, ShowerHead, Snowflake, Soup, Target, Tv, Utensils, WashingMachine, Wind, Wrench, type LucideProps,
} from "lucide-react";

const DEVICE: Record<string, typeof Wrench> = {
  washer: WashingMachine,
  air_conditioner: AirVent,
  refrigerator: Refrigerator,
  television: Tv,
  ro_purifier: Droplet,
  robot_vacuum: Bot,
  cooktop: Target, // the rings of a hob
  rice_cooker: CookingPot,
  air_fryer: Drumstick,
  fan: Fan,
  water_heater: ShowerHead,
  dryer: Shirt,
  dishwasher: Utensils,
  freezer: Snowflake,
  oven: Microwave,
  range_hood: Wind,
  pressure_cooker: Soup,
  kettle: Coffee,
  blender: CupSoda,
  air_cooler: Fan,
  air_purifier: Filter,
  dehumidifier: Droplets,
  room_heater: Heater,
  iron: Shirt,
  water_dispenser: GlassWater,
  vacuum_cleaner: Brush,
  lighting: Lightbulb,
  microwave: Microwave,
  gas_appliance: Flame,
};

export function DeviceIcon({ category, ...props }: { category?: string | null } & LucideProps) {
  const Icon = DEVICE[category ?? ""] ?? Wrench;
  return <Icon aria-hidden {...props} />;
}

const ANGLES = [-100, -50, 0, 50, 100];
type DialProps = { size?: number; at?: 0 | 1 | 2 | 3 | 4; waiting?: boolean };

/** The AMA mark: the programme knob of an appliance, with five positions. `at` turns the pointer. */
export function Dial({ size = 28, at = 3, waiting = false }: DialProps) {
  return (
    <svg className={waiting ? "dial waiting" : "dial"} width={size} height={size} viewBox="0 0 32 32" aria-hidden>
      {ANGLES.map((a, i) => (
        <circle key={a} className={i === at ? "tick on" : "tick"} cx="16" cy="2.6" r="1.75" transform={`rotate(${a} 16 16)`} />
      ))}
      <circle className="knob" cx="16" cy="16" r="9.6" />
      <path className="pointer" d="M16 12.6V9.2" style={{ rotate: `${ANGLES[at]}deg` }} />
    </svg>
  );
}
