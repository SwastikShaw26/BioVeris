import { useEffect, useState } from "react";
import type { Health } from "../hooks/useApi";

const LINKS = [
  { id: "overview", label: "Overview" },
  { id: "simulate", label: "Simulate" },
  { id: "runs", label: "Runs" },
] as const;

const STATUS_TEXT: Record<Health, string> = {
  checking: "Checking API",
  online: "API online",
  offline: "API offline",
};

export default function Nav({ health }: { health: Health }) {
  const [active, setActive] = useState<string>("overview");
  const [scrolled, setScrolled] = useState(false);

  useEffect(() => {
    const onScroll = () => {
      setScrolled(window.scrollY > 40);
      // The section whose top has most recently passed the upper third of the screen.
      let current: string = LINKS[0].id;
      for (const link of LINKS) {
        const el = document.getElementById(link.id);
        if (el && el.getBoundingClientRect().top <= window.innerHeight * 0.34) current = link.id;
      }
      setActive(current);
    };
    onScroll();
    window.addEventListener("scroll", onScroll, { passive: true });
    window.addEventListener("resize", onScroll);
    return () => {
      window.removeEventListener("scroll", onScroll);
      window.removeEventListener("resize", onScroll);
    };
  }, []);

  return (
    <header className={`nav ${scrolled ? "nav--solid" : ""}`}>
      <a href="#overview" className="nav-brand">
        BioVeris
      </a>

      <nav aria-label="Sections" className="nav-links">
        {LINKS.map((l) => (
          <a
            key={l.id}
            href={`#${l.id}`}
            className={active === l.id ? "is-active" : ""}
            aria-current={active === l.id ? "true" : undefined}
          >
            {l.label}
          </a>
        ))}
      </nav>

      <div className="nav-end">
        <span className={`status status--${health}`} role="status">
          <i aria-hidden="true" />
          {STATUS_TEXT[health]}
        </span>
        <a href="#simulate" className="btn btn-primary btn-sm">
          Run simulation
        </a>
      </div>
    </header>
  );
}
