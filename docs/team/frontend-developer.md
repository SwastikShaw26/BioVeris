# Frontend Developer Assignment — Teammate 1

## Scope
UI/UX and user-facing components for the BioVeris platform. This role owns the landing page, dashboard, simulation configuration interface, parameter controls, graphs and results visualization, history and report interface, and responsive design.

## Responsibilities

### UI/UX
- Create intuitive and accessible user interfaces
- Follow design specifications and branding guidelines
- Ensure consistent visual language across all screens
- Implement responsive design for mobile, tablet, and desktop

### Landing Page
- Project description and value proposition
- Key features overview
- Getting started guide
- Links to documentation and demo

### Dashboard
- Overview of active simulations
- Recent results and history
- Quick configuration shortcuts
- System status indicators

### Simulation Configuration Interface
- Model selection dropdown (SBML models)
- Parameter input controls
- Simulation time range selector
- Initial condition controls
- Configure button to start simulation

### Parameter Controls
- Numeric input fields with validation
- Slider controls for continuous parameters
- Dropdown selections for discrete options
- Real-time parameter preview
- Help text and tooltips for each parameter

### Graphs and Results Visualization
- Time series graphs of simulation species/concentrations
- Recharts integration for interactive charts
- Downloadable charts and reports
- Comparison view for multiple simulations
- Real-time updates as simulation progresses

### History and Report Interface
- List of past simulations
- Filter by date, model, parameters
- View and download result reports
- Delete old simulation records
- Export results (CSV, JSON formats)

### Responsive Design
- Mobile-first approach
- Touch-friendly controls
- Collapsible sidebar navigation
- Adaptive layout for different screen sizes

## Working Approach
- Use mock data for simulation results initially
- Connect to FastAPI backend via established API contracts
- Follow React + TypeScript + Tailwind CSS conventions
- Implement accessibility (a11y) best practices
- Coordinate with Technical Lead on API contract stability
- Prioritize user experience and clear visualization of biological results

## Success Criteria (Phase 0)
- [x] Repository structure established
- [x] AGENTS.md with frontend conventions
- [x] No dependencies installed (pending Phase 1)
- [x] Mock data infrastructure ready

## Notes
- This role works independently using mock data
- API contracts will be defined by the Technical Lead
- Focus on UI polish, visualization, and user workflow
- Do not implement actual simulation execution (backend responsibility)