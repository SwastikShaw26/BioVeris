import { API_BASE } from "../lib/api";

export default function Footer() {
  return (
    <footer className="footer">
      <p>
        BioVeris is for research use only. Its models are not clinically validated, and its results are not
        patient-specific predictions.
      </p>
      <a href={`${API_BASE}/docs`} target="_blank" rel="noreferrer noopener">
        API documentation
      </a>
    </footer>
  );
}
