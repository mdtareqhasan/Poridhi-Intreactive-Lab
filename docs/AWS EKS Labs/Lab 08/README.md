# Deploying a Full-Stack Application on EKS

> **Animated diagrams:** dark-theme animated figures are embedded at each step below (in `images/animated/`); original screenshots are kept where they add proof.

In this lab, you will deploy a full-stack Todo application on Amazon EKS. The application consists of a React frontend, a Flask backend API, and a PostgreSQL database. You will create Kubernetes manifests from scratch, deploy all components to EKS, and expose the application to the internet using a LoadBalancer Service.


## Application Architecture

The Todo application follows a simple three-tier architecture:

![](https://raw.githubusercontent.com/poridhiEng/lab-asset/6abad5dc1849f30d34fc7e398bde086055d599c8/AWS%20EKS%20Labs/Lab%2008/images/2.svg)

![Browser through LoadBalancer to React/Nginx frontend, /api proxied to Flask backend, backend reading PostgreSQL over internal ClusterIP.](images/animated/three-tier.svg)

We'll be using this project for this lab: [To-Do Application using React-Flask](https://github.com/poridhioss/todo-app-react-flask.git)

### **React Frontend**

A minimal React app built with Vite, served by Nginx. It provides the user interface for creating, completing, and deleting todos. Nginx also proxies `/api` requests to the Flask backend.

```bash
frontend/
├── src/
│   ├── main.jsx    # React entry point
│   └── App.jsx     # Main component
├── index.html      # HTML shell loaded by Vite
├── package.json    # Dependencies
├── vite.config.js  # Vite dev server config
├── nginx.conf      # Production Nginx config
└── Dockerfile      # Multi-stage
```

- **`App.jsx`** — Single component that manages todo state. Calls `fetch()` against `/api/todos` for all CRUD operations.
- **`nginx.conf`** — Serves the built React files on port 80 and reverse-proxies any `/api/` request to the Flask backend, so the frontend and backend share the same origin.
- **`Dockerfile`** — Stage 1 uses `node:20-alpine` to run `npm install && npm run build`. Stage 2 copies the built `dist/` into `nginx:alpine` and applies the custom `nginx.conf`.

### **Flask Backend**  

A Python REST API built with Flask and SQLAlchemy. It exposes CRUD endpoints at `/api/todos` and a health check at `/health`. Uses Gunicorn as the production WSGI server.

```bash
backend/
├── app.py           # Flask app — defines model and endpoints
├── requirements.txt # Dependencies
└── Dockerfile       # Dockerfile to build docker image
```

- **`app.py`** — Defines a `Todo` SQLAlchemy model (id, title, completed, created_at) and five routes:
  - `GET /health` — Returns `{"status": "ok"}` for health checks.
  - `GET /api/todos` — Lists all todos ordered by creation date.
  - `POST /api/todos` — Creates a new todo (expects `{"title": "..."}` JSON body).
  - `PUT /api/todos/<id>` — Updates a todo's title or completed status.
  - `DELETE /api/todos/<id>` — Deletes a todo.
- **`Dockerfile`** — Uses `python:3.11-slim`, installs dependencies from `requirements.txt`, and runs Gunicorn with 2 workers on port 5000.

### **PostgreSQL Database**

Stores todo items with fields for id, title, completed status, and creation timestamp. The backend auto-creates the `todos` table on startup via `db.create_all()`.


## Task Description

![](https://raw.githubusercontent.com/poridhiEng/lab-asset/6abad5dc1849f30d34fc7e398bde086055d599c8/AWS%20EKS%20Labs/Lab%2008/images/4.svg)

In this hands-on lab, we will do the following tasks:
   - Configure the AWS CLI
   - Install and configure `kubectl` and `eksctl`
   - Create an Amazon EKS cluster with a managed node group
   - Clone the Todo app project and build Docker images
   - Push images to Docker Hub
   - Create Kubernetes namespace and deploy PostgreSQL
   - Deploy the Flask backend and React frontend with a LoadBalancer Service
   - Verify the deployment and test the application
   - Clean up all resources

The step-by-step implementation is given below.


## Step 1: Configure AWS CLI

Run the following command to configure the AWS CLI with your credentials:

```bash
aws configure
```

Provide your **AWS Access Key ID**, **Secret Access Key**, **Default region** (`ap-southeast-1`), and **Default output format** (`json`).


## Step 2: Install and Set Up `kubectl`

`kubectl` is the command-line tool for interacting with Kubernetes clusters.

1. Download `kubectl`:

    ```bash
    sudo curl --silent --location -o /usr/local/bin/kubectl \
      https://s3.us-west-2.amazonaws.com/amazon-eks/1.22.6/2022-03-09/bin/linux/amd64/kubectl
    ```

2. Make the binary executable:

    ```bash
    sudo chmod +x /usr/local/bin/kubectl
    ```

3. Verify the installation:

    ```bash
    kubectl version --short --client
    ```


## Step 3: Install and Set Up `eksctl`

`eksctl` is a CLI tool for creating and managing EKS clusters.

1. Download and extract `eksctl`:

    ```bash
    curl --silent --location \
      "https://github.com/weaveworks/eksctl/releases/latest/download/eksctl_$(uname -s)_amd64.tar.gz" \
      | tar xz -C /tmp
    ```

2. Move the binary to your PATH:

    ```bash
    sudo mv /tmp/eksctl /usr/local/bin
    ```

3. Verify the installation:

    ```bash
    eksctl version
    ```


## Step 4: Create an Amazon EKS Cluster

![](https://raw.githubusercontent.com/poridhiEng/lab-asset/6abad5dc1849f30d34fc7e398bde086055d599c8/AWS%20EKS%20Labs/Lab%2008/images/1.svg)

Create a new EKS cluster without a node group:

```bash
eksctl create cluster \
  --name todo-cluster \
  --version 1.35 \
  --region ap-southeast-1 \
  --zones ap-southeast-1a,ap-southeast-1b \
  --without-nodegroup
```

This process takes approximately 10-15 minutes. You can login to the console and checkout the created resources, such as: VPC, Subnets, Routing Tables, NAT Gateway, Internet, Gateway, EKS Cluster etc.


## Step 5: Create Node Group

Create a managed node group to run the application workloads:

```bash
eksctl create nodegroup \
  --cluster=todo-cluster \
  --name=todo-nodes \
  --region=ap-southeast-1 \
  --node-type=t3.medium \
  --managed \
  --nodes=2 \
  --nodes-min=2 \
  --nodes-max=3
```

After the node group is created, update your kubeconfig:

```bash
aws eks update-kubeconfig --name todo-cluster --region ap-southeast-1
```

Verify the nodes are ready:

```bash
kubectl get nodes
```

You should see 2 nodes in `Ready` state.

Expected output: 

![kubectl get pods shows 1 PostgreSQL, 2 backend and 2 frontend pods all Running in todo-app.](images/animated/verify-crud.svg)

```bash
NAME                                               STATUS   ROLES    AGE   VERSION
ip-192-168-0-66.ap-southeast-1.compute.internal    Ready    <none>   68m   v1.35.0-33+37970203ae1a44
ip-192-168-39-31.ap-southeast-1.compute.internal   Ready    <none>   68m   v1.35.0-33+37970203ae1a44
```


## Step 6: Clone the Todo App Project

Clone the Todo application repository:

```bash
git clone https://github.com/poridhioss/todo-app-react-flask.git
cd todo-app-react-flask
```


You can run and test the application using:

```bash
docker compose up -d
```

Create a load balancer using IP and port `8080` for frontend. Access the Load balancer URL to see the application. 

## Step 7: Build and Push Docker Images to Docker Hub

1. Log in to Docker Hub:

    ```bash
    docker login
    ```

2. Build and push the **Backend** image:

    ```bash
    docker build -t <DOCKER_USERNAME>/todo-backend-flask:latest ./backend
    docker push <DOCKER_USERNAME>/todo-backend-flask:latest
    ```

3. Build and push the **Frontend** image:

    ```bash
    docker build -t <DOCKER_USERNAME>/todo-backend-react:latest ./frontend
    docker push <DOCKER_USERNAME>/todo-backend-react:latest
    ```

> **Note:** Replace `<DOCKER_USERNAME>` with your actual Docker Hub username throughout this lab.


![Build frontend and backend images from their Dockerfiles and push both to Docker Hub.](images/animated/build-images.svg)

## Step 8: Create Kubernetes Namespace

Create a dedicated namespace for the Todo app:

```bash
kubectl create namespace todo-app
```


## Step 9: Deploy PostgreSQL Database

The PostgreSQL database requires three Kubernetes resources in a single manifest file:

- **Secret**: Stores the database credentials (`POSTGRES_USER` and `POSTGRES_PASSWORD`) as base64-encoded values. Using a Secret keeps sensitive data separate from the deployment configuration and avoids hardcoding passwords in pod specs.

- **Deployment**: Runs a single replica of the `postgres:15-alpine` image. It references the Secret for credentials, sets `POSTGRES_DB` to create the `tododb` database on startup, and mounts an `emptyDir` volume for data storage. A readiness probe uses `pg_isready` to ensure the database is accepting connections before the pod is marked as ready.

- **Service (ClusterIP)**: Exposes PostgreSQL on port 5432 internally within the cluster. The backend pods will connect to this service using the DNS name `postgres`.

Create a `k8s` directory to store all Kubernetes manifests:

```bash
mkdir -p k8s
```

Create the PostgreSQL deployment manifest:

![Secret, Deployment and ClusterIP Service in one file: credentials from the Secret, readiness probe pg_isready, DNS name postgres.](images/animated/postgres-deploy.svg)

```bash
cat <<'EOF' > k8s/postgres.yaml
apiVersion: v1
kind: Secret
metadata:
  name: postgres-secret
  namespace: todo-app
type: Opaque
data:
  POSTGRES_USER: cG9zdGdyZXM=
  POSTGRES_PASSWORD: cG9zdGdyZXM=
---
apiVersion: apps/v1
kind: Deployment
metadata:
  name: postgres
  namespace: todo-app
  labels:
    app: postgres
spec:
  replicas: 1
  selector:
    matchLabels:
      app: postgres
  template:
    metadata:
      labels:
        app: postgres
    spec:
      containers:
        - name: postgres
          image: postgres:15-alpine
          ports:
            - containerPort: 5432
          env:
            - name: POSTGRES_USER
              valueFrom:
                secretKeyRef:
                  name: postgres-secret
                  key: POSTGRES_USER
            - name: POSTGRES_PASSWORD
              valueFrom:
                secretKeyRef:
                  name: postgres-secret
                  key: POSTGRES_PASSWORD
            - name: POSTGRES_DB
              value: "tododb"
          volumeMounts:
            - name: postgres-storage
              mountPath: /var/lib/postgresql/data
          resources:
            requests:
              memory: "128Mi"
              cpu: "100m"
            limits:
              memory: "256Mi"
              cpu: "250m"
          readinessProbe:
            exec:
              command:
                - pg_isready
                - -U
                - postgres
                - -d
                - tododb
            initialDelaySeconds: 10
            periodSeconds: 10
      volumes:
        - name: postgres-storage
          emptyDir: {}
---
apiVersion: v1
kind: Service
metadata:
  name: postgres
  namespace: todo-app
spec:
  selector:
    app: postgres
  ports:
    - port: 5432
      targetPort: 5432
  type: ClusterIP
EOF
```

Apply the manifest:

```bash
kubectl apply -f k8s/postgres.yaml
```

Wait for the database pod to be running:

```bash
kubectl get pods -n todo-app -w
```

Press `Ctrl+C` once the pod shows `1/1 Running`.


## Step 10: Deploy Flask Backend

The backend requires two Kubernetes resources:

- **Deployment**: Runs 2 replicas of the Flask API container for availability. The `DATABASE_URL` environment variable points to the PostgreSQL Service created in the previous step (`postgres:5432`). It includes a liveness probe and a readiness probe, both hitting the `/health` endpoint — the liveness probe restarts unhealthy containers, while the readiness probe ensures traffic is only sent to pods that are ready to serve requests.

- **Service (ClusterIP)**: Exposes the backend on port 5000 internally. The frontend's Nginx will proxy `/api` requests to this service using the DNS name `backend`.

![Backend deployment with 2 replicas resolves the database as postgres:5432 and exposes it internally as backend:5000.](images/animated/backend-deploy.svg)

Create the backend deployment manifest:

```bash
cat <<'EOF' > k8s/backend.yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: backend
  namespace: todo-app
  labels:
    app: backend
spec:
  replicas: 2
  selector:
    matchLabels:
      app: backend
  template:
    metadata:
      labels:
        app: backend
    spec:
      containers:
        - name: backend
          image: <DOCKER_USERNAME>/todo-backend-flask:latest
          ports:
            - containerPort: 5000
          env:
            - name: DATABASE_URL
              value: "postgresql://postgres:postgres@postgres:5432/tododb"
          resources:
            requests:
              memory: "128Mi"
              cpu: "100m"
            limits:
              memory: "256Mi"
              cpu: "250m"
          livenessProbe:
            httpGet:
              path: /health
              port: 5000
            initialDelaySeconds: 30
            periodSeconds: 30
            timeoutSeconds: 10
          readinessProbe:
            httpGet:
              path: /health
              port: 5000
            initialDelaySeconds: 10
            periodSeconds: 10
            timeoutSeconds: 5
---
apiVersion: v1
kind: Service
metadata:
  name: backend
  namespace: todo-app
spec:
  selector:
    app: backend
  ports:
    - port: 5000
      targetPort: 5000
  type: ClusterIP
EOF
```

> **Important:** Replace `<DOCKER_USERNAME>` with your actual Docker Hub username in the `image` field before applying.

Apply the manifest:

```bash
kubectl apply -f k8s/backend.yaml
```


## Step 11: Deploy React Frontend

The frontend requires three Kubernetes resources:

- **ConfigMap**: Contains the Nginx `default.conf` configuration. This config serves the React static files at `/`, proxies `/api/` requests to the backend Service at `http://backend:5000/api/`, and provides a `/health` endpoint for load balancer health checks. We use a ConfigMap rather than baking the config into the Docker image so that the proxy target can be adjusted for the Kubernetes environment without rebuilding.

- **Deployment**: Runs 2 replicas of the frontend container. It mounts the ConfigMap as a file at `/etc/nginx/conf.d/default.conf`, overriding the default Nginx config baked into the image. Liveness and readiness probes hit the `/health` endpoint on port 80.

- **Service (LoadBalancer)**: Unlike the other services which use ClusterIP, this service uses type `LoadBalancer` to provision an external load balancer on AWS. This is the single entry point for all user traffic — it receives requests on port 80 and forwards them to the frontend Nginx pods, which in turn serve the UI or proxy API calls to the backend.

Create the frontend deployment manifest:

![ConfigMap nginx.conf mounted into frontend pods: / serves React, /api/ proxied to backend:5000, LoadBalancer is the only public door.](images/animated/frontend-proxy.svg)

```bash
cat <<'EOF' > k8s/frontend.yaml
apiVersion: v1
kind: ConfigMap
metadata:
  name: frontend-nginx-config
  namespace: todo-app
data:
  default.conf: |
    server {
        listen 80;
        server_name localhost;

        root /usr/share/nginx/html;
        index index.html;

        location / {
            try_files $uri $uri/ /index.html;
        }

        location /api/ {
            proxy_pass http://backend:5000/api/;
            proxy_set_header Host $host;
            proxy_set_header X-Real-IP $remote_addr;
            proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        }

        location /health {
            return 200 '{"status":"ok","service":"frontend"}';
            add_header Content-Type application/json;
        }
    }
---
apiVersion: apps/v1
kind: Deployment
metadata:
  name: frontend
  namespace: todo-app
  labels:
    app: frontend
spec:
  replicas: 2
  selector:
    matchLabels:
      app: frontend
  template:
    metadata:
      labels:
        app: frontend
    spec:
      containers:
        - name: frontend
          image: <DOCKER_USERNAME>/todo-frontend-react:latest
          ports:
            - containerPort: 80
          volumeMounts:
            - name: nginx-config
              mountPath: /etc/nginx/conf.d/default.conf
              subPath: default.conf
          resources:
            requests:
              memory: "64Mi"
              cpu: "50m"
            limits:
              memory: "128Mi"
              cpu: "100m"
          livenessProbe:
            httpGet:
              path: /health
              port: 80
            initialDelaySeconds: 10
            periodSeconds: 30
          readinessProbe:
            httpGet:
              path: /health
              port: 80
            initialDelaySeconds: 5
            periodSeconds: 10
      volumes:
        - name: nginx-config
          configMap:
            name: frontend-nginx-config
---
apiVersion: v1
kind: Service
metadata:
  name: frontend
  namespace: todo-app
spec:
  selector:
    app: frontend
  ports:
    - port: 80
      targetPort: 80
  type: LoadBalancer
EOF
```

> **Important:** Replace `<DOCKER_USERNAME>` with your actual Docker Hub username in the `image` field before applying.

Apply the manifest:

```bash
kubectl apply -f k8s/frontend.yaml
```

Wait for the LoadBalancer to get an external hostname (this takes 2-3 minutes):

```bash
kubectl get svc frontend -n todo-app -w
```

Once the `EXTERNAL-IP` column changes from `<pending>` to a hostname, press `Ctrl+C` and save it:

```bash
export APP_URL=$(kubectl get svc frontend -n todo-app -o jsonpath='{.status.loadBalancer.ingress[0].hostname}')
echo "Application URL: http://$APP_URL"
```

Verify all pods are running:

```bash
kubectl get pods -n todo-app
```

Expected output:

```
NAME                        READY   STATUS    RESTARTS   AGE
backend-xxxxx-xxxxx         1/1     Running   0          1m
backend-xxxxx-xxxxx         1/1     Running   0          1m
frontend-xxxxx-xxxxx        1/1     Running   0          30s
frontend-xxxxx-xxxxx        1/1     Running   0          30s
postgres-xxxxx-xxxxx        1/1     Running   0          2m
```


### Network Topology

![](https://raw.githubusercontent.com/poridhiEng/lab-asset/6abad5dc1849f30d34fc7e398bde086055d599c8/AWS%20EKS%20Labs/Lab%2008/images/3.svg)

![One click round trip: React UI to nginx frontend, /api proxy to Flask backend, SQL to PostgreSQL, JSON response back.](images/animated/request-lifecycle.svg)

## Step 12: Verify the Deployment

Check all resources in the namespace:

```bash
kubectl get all -n todo-app
```

You should see:
- **5 pods** — 1 PostgreSQL + 2 backend + 2 frontend
- **3 services** — postgres (ClusterIP), backend (ClusterIP), frontend (LoadBalancer)
- **3 deployments** — all showing READY




Test the application through the LoadBalancer:

```bash
# Health check
curl http://$APP_URL/health

# Create a todo
curl -X POST http://$APP_URL/api/todos \
  -H "Content-Type: application/json" \
  -d '{"title":"Learn Kubernetes"}'

# List todos
curl http://$APP_URL/api/todos
```

You can also open `http://<APP_URL>` in your browser to access the Todo app UI.

![alt text](https://raw.githubusercontent.com/poridhiEng/lab-asset/6abad5dc1849f30d34fc7e398bde086055d599c8/AWS%20EKS%20Labs/Lab%2008/images/image.png)


## Step 13: Test the Full Application

Let's walk through the complete workflow using curl:

### 1. Create Todos

```bash
curl -X POST http://$APP_URL/api/todos \
  -H "Content-Type: application/json" \
  -d '{"title":"Deploy app on EKS"}'

curl -X POST http://$APP_URL/api/todos \
  -H "Content-Type: application/json" \
  -d '{"title":"Set up ALB Ingress"}'

curl -X POST http://$APP_URL/api/todos \
  -H "Content-Type: application/json" \
  -d '{"title":"Write documentation"}'
```

### 2. List All Todos

```bash
curl http://$APP_URL/api/todos
```

You should see all 3 todos in the response.

### 3. Mark a Todo as Completed

```bash
curl -X PUT http://$APP_URL/api/todos/1 \
  -H "Content-Type: application/json" \
  -d '{"completed": true}'
```

### 4. Delete a Todo

```bash
curl -X DELETE http://$APP_URL/api/todos/2
```

### 5. Verify Final State

```bash
curl http://$APP_URL/api/todos
```

This confirms the full CRUD workflow is working through the LoadBalancer → Frontend (Nginx) → Backend (Flask) → PostgreSQL pipeline.



![PostgreSQL first, then backend, then frontend behind one LoadBalancer, verified by CRUD curls.](images/animated/recap-todo.svg)
## Conclusion

In this lab, you successfully deployed a full-stack Todo application on Amazon EKS. You built Docker images for a React frontend and Flask backend, pushed them to Docker Hub, and created Kubernetes manifests for all components including PostgreSQL, the backend API, and the frontend. The frontend was exposed to the internet using a LoadBalancer Service. This demonstrated a clean pattern for deploying web applications on EKS with health checks, resource limits, and a proper separation of frontend, backend, and database tiers.
