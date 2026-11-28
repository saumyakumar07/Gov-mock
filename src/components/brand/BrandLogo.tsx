/**
 * Generic site identity, defined once and used on every page. Text-only, with
 * no company name or logo image.
 */
export const PLATFORM_NAME = "RRB Clerk Mock Test";
export const TAGLINE = "Practice for the IBPS RRB Office Assistant examination";

interface Props {
  /** Approximate rendered height in pixels. */
  height?: number;
  className?: string;
}

export default function BrandLogo({ height = 40, className = "" }: Props) {
  const badge = Math.round(height * 0.9);
  return (
    <div className={`flex items-center gap-2.5 ${className}`} style={{ height }}>
      <span
        aria-hidden
        className="flex items-center justify-center rounded-lg bg-blue-600 text-white font-bold"
        style={{ height: badge, width: badge, fontSize: Math.round(badge * 0.42) }}
      >
        RC
      </span>
      <span className="font-semibold text-zinc-50 whitespace-nowrap" style={{ fontSize: Math.max(14, Math.round(height * 0.42)) }}>
        {PLATFORM_NAME}
      </span>
    </div>
  );
}
