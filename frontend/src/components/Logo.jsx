import { Link } from "react-router";
import { BRAND } from "../brand";

/** An open book whose ideas form a connected graph. Keep in step with public/logo.svg. */
export function LogoMark({ className = "size-8" }) {
  return <img src="/logo.svg" alt="" className={`shrink-0 ${className}`} />;
}

export function Logo({ to = "/", compact = false }) {
  return (
    <Link to={to} className="flex items-center gap-2.5 rounded-lg" aria-label={`${BRAND.name} home`}>
      <LogoMark />
      {!compact && <span className="font-display text-lg font-bold whitespace-nowrap">{BRAND.name}</span>}
    </Link>
  );
}
