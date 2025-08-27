# ProcessPilot Backend

This repository contains the backend services for the ProcessPilot platform. It consists of a Python service for AI/ML and APIs, and a Java service for enterprise integration and performance-critical tasks.

## Directory Structure

-   `python/`: Contains the AI/ML and API services.
-   `java/`: Contains the enterprise integration and performance-critical services.

## Python API Service

### Running the service

To run the service, execute the following commands from the `python` directory:

1.  Activate the virtual environment: `.\.venv\Scripts\activate`
2.  Start the development server: `uvicorn src.api.main:app --reload`

The API will be available at `http://127.0.0.1:8000`.

### API Endpoints

-   `GET /processes`: Returns a list of all processes.
-   `GET /processes/{process_id}`: Returns a single process by its ID.
-   `POST /processes`: Creates a new process.
-   `PUT /processes/{process_id}`: Updates an existing process.
-   `DELETE /processes/{process_id}`: Deletes a process.
-   `GET /processes/{process_id}/optimization-suggestions`: Returns a list of optimization suggestions for a given process.

### Containerization

To build the Docker image for the Python service, navigate to the `python` directory and run:

```bash
docker build -t processpilot-python .
```

To run the Docker container:

```bash
docker run -p 8000:8000 processpilot-python
```

## Java Service

This service handles both enterprise integration and performance-critical tasks.

### Running the service

To run the service, you will need Java and Maven installed. Then, from the `java` directory, run:

```
mvn spring-boot:run
```

The service will be available at `http://localhost:8080`.

### API Endpoints

-   `GET /processes`: Returns a list of all processes.
-   `GET /analytics/performance`: Returns a map of performance analytics.
-   `POST /integrations/receive`: Receives data from external systems.
-   `POST /integrations/events`: Receives system events from external systems.

### Containerization

To build the Docker image for the Java service, navigate to the `java` directory and run:

```bash
docker build -t processpilot-java .
```

To run the Docker container:

```bash
docker run -p 8080:8080 processpilot-java
```

## Getting Started

(Instructions to be added later)