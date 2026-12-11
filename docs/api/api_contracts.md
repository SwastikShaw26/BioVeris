# BioVeris — Preliminary API Contracts

## Base URL
All endpoints prefix with `/api/v1`

## Common Headers
```
Authorization: Bearer <token>
Content-Type: application/json
Accept: application/json
```

## Error Responses

| Status Code | Error Type | Message |
|-------------|------------|---------|
| 400 | bad_request | Invalid request parameters |
| 401 | unauthorized | Missing or invalid authentication token |
| 403 | forbidden | Insufficient permissions |
| 422 | validation_error | Request body validation failed |
| 500 | internal_error | Unexpected server error |
| 503 | service_unavailable | Simulation worker or backend unavailable |

## Error Response Body
```json
{
  "error": "bad_request",
  "message": "Invalid simulation parameters",
  "details": null,
  "path": "/api/v1/simulations/"
}
```

## Endpoints

### Simulations

#### Create Simulation
```
POST /api/v1/simulations/
```
**Request:**
```json
{
  "model_id": "integer",
  "parameters": {
    "parameter_name": "value",
    "another_param": 3.14
  },
  "simulation_time": 100.0,
  "time_step": 0.1
}
```

**Response (202):**
```json
{
  "id": "uuid",
  "status": "queued",
  "model_id": 1,
  "created_at": "2026-12-10T10:00:00Z",
  "updated_at": "2026-12-10T10:00:00Z"
}
```

#### Get Simulation Status
```
GET /api/v1/simulations/{simulation_id}
```

**Response (200):**
```json
{
  "id": "uuid",
  "status": "completed|running|failed|queued",
  "result": {
    "concentrations": [[0, 1.0], [1, 0.8], ...],
    "time_points": [0, 0.1, 0.2, ...]
  },
  "model_id": 1,
  "completed_at": "2026-12-10T10:05:00Z",
  "execution_time_seconds": 4.5
}
```

#### List Simulations
```
GET /api/v1/simulations/
```
**Query Parameters:**
- `status`: filter by status
- `limit`: int (default 50)
- `offset`: int (default 0)

**Response:** Pagination with simulation summary objects.

### Models

#### List Models
```
GET /api/v1/models/
```
**Response:** Array of model metadata objects including SBML content URL, citation, licence status.

#### Get Model
```
GET /api/v1/models/{model_id}
```
**Response:** Full model metadata, SBML XML content, citation references, licence verification status.

### Explanation

#### Request AI Explanation
```
POST /api/v1/explain/{simulation_id}
```

**Response (200):**
```json
{
  "simulation_id": "uuid",
  "explanation": "The concentration of species X rapidly increases during the first 10 time units, then plateaus as the system reaches equilibrium. This behavior is consistent with the Michaelis-Menten kinetics described in [Smith et al., 2020].",
  "citations": [
    {
      "title": "Michaelis-Menten Kinetics in Enzyme Reaction Models",
      "authors": ["Smith", "Johnson"],
      "year": 2020,
      "doi": "10.1234/michaelis2020",
      "source": "published paper"
    }
  ],
  "verified_results": {
    "max_concentration": 1.0,
    "equilibrium_time": 15.0,
    "species": "X"
  }
}
```

## Rate Limiting
- Default: 100 requests/minute per IP
- Simulation creation: 10 requests/minute per IP
- Explanation requests: 30 requests/minute per IP

## WebSocket (Optional, Future)
- `ws://<host>/ws/simulations/{id}` — Real-time status updates
- `ws://<host>/ws/explanations/{id}` — Real-time explanation generation