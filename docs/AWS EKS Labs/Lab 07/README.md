# Deploying E-commerce Microservices on EKS

> **Animated diagrams:** dark-theme animated figures are embedded at each step below (in `images/animated/`); original screenshots are kept where they add proof.

In this lab, you will learn how to deploy a complete e-commerce microservices application on Amazon EKS (Elastic Kubernetes Service). The application consists of four FastAPI microservices (User, Product, Order, and Inventory), backed by PostgreSQL and MongoDB databases, with an Nginx API gateway as the single entry point. You will create all Kubernetes manifests from scratch and deploy the entire stack on a managed EKS cluster.


## Microservices Architecture

The e-commerce application follows a microservices architecture where each service is independently deployable and communicates with others via synchronous HTTP REST calls through an Nginx API gateway. We will be using this project for the deployment: [E-commerce-Microservices](https://github.com/poridhioss/E-commerce-Microservices)

**Amazon EKS** (Elastic Kubernetes Service) is a managed Kubernetes service that simplifies deploying, managing, and scaling containerized applications using Kubernetes on AWS.

**Nginx API Gateway** acts as the single entry point for all client requests, routing them to the appropriate backend microservice based on the URL path.

**FastAPI Microservices** are the four backend services that handle specific business domains:

- **User Service** (port 8003) — Handles user registration, authentication, and JWT token management. Backed by PostgreSQL.
- **Product Service** (port 8000) — Manages product catalog (CRUD operations). Backed by MongoDB. Communicates with Inventory Service.
- **Order Service** (port 8001) — Processes customer orders. Backed by MongoDB. Communicates with User, Product, and Inventory services.
- **Inventory Service** (port 8002) — Tracks product stock levels. Backed by PostgreSQL. Communicates with Product Service.

The architecture diagram below shows how requests flow through the system:

![](https://raw.githubusercontent.com/poridhiEng/lab-asset/6abad5dc1849f30d34fc7e398bde086055d599c8/AWS%20EKS%20Labs/Lab%2007/images/4.svg)

![Browser enters through the Nginx gateway, routed to user, product, order and inventory services, each backed by its own PostgreSQL or MongoDB.](images/animated/arch-overview.svg)


## Task

![](https://raw.githubusercontent.com/poridhiEng/lab-asset/6abad5dc1849f30d34fc7e398bde086055d599c8/AWS%20EKS%20Labs/Lab%2007/images/5.svg)

In this hands-on lab, we will do the following tasks:
   - Configure the AWS CLI
   - Install and configure `kubectl` and `eksctl`
   - Create an Amazon EKS cluster with a managed node group
   - Clone the microservices project and build Docker images
   - Push images to Docker Hub
   - Create Kubernetes namespace, secrets, and config maps
   - Deploy databases (PostgreSQL and MongoDB)
   - Deploy application microservices
   - Deploy the Nginx API gateway with a LoadBalancer service
   - Verify the deployment and test the full API workflow
   - Clean up all resources

The step-by-step implementation is given below.


## Step 1: Configure AWS CLI

Run the following command to configure the AWS CLI with your credentials:

```bash
aws configure
```

Provide your **AWS Access Key ID**, **Secret Access Key**, **Default region** (`ap-southeast-1`), and **Default output format** (`json`).


## Step 2: Install and Set Up `kubectl`

`kubectl` is the command-line tool for interacting with Kubernetes clusters. Installing and configuring `kubectl` allows you to manage your EKS cluster from the command line.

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

`eksctl` is a CLI tool for creating and managing EKS clusters. It simplifies cluster provisioning with a single command.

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

Create a new EKS cluster without a node group. The node group will be added separately in the next step.

```bash
eksctl create cluster \
  --name ecommerce-cluster \
  --version 1.35 \
  --region ap-southeast-1 \
  --zones ap-southeast-1a,ap-southeast-1b \
  --without-nodegroup
```

- **`--name`**: Name of the EKS cluster.
- **`--version`**: Kubernetes version.
- **`--region`**: AWS region for the cluster.
- **`--zones`**: Availability zones for high availability.
- **`--without-nodegroup`**: Creates the control plane only; worker nodes are added next.

This process takes approximately 10-15 minutes.


## Step 5: Create Node Group

Create a managed node group with `t3.medium` instances to run the microservices workloads:

```bash
eksctl create nodegroup \
  --cluster=ecommerce-cluster \
  --name=ecommerce-nodes \
  --region=ap-southeast-1 \
  --node-type=t3.medium \
  --managed \
  --nodes=2 \
  --nodes-min=2 \
  --nodes-max=3
```

- **`--node-type`**: Instance type for worker nodes. `t3.medium` provides 2 vCPUs and 4 GiB memory, sufficient for our 9 pods.
- **`--nodes`**: Desired number of nodes.
- **`--nodes-min / --nodes-max`**: Auto-scaling range.

After the node group is created, update your kubeconfig:

```bash
aws eks update-kubeconfig --name ecommerce-cluster --region ap-southeast-1
```

Verify the nodes are ready:

```bash
kubectl get nodes
```

Expected output: 

```bash
NAME                                               STATUS   ROLES    AGE     VERSION
ip-192-168-18-16.ap-southeast-1.compute.internal   Ready    <none>   9m15s   v1.35.0-33+37970203ae1a44
ip-192-168-63-54.ap-southeast-1.compute.internal   Ready    <none>   9m16s   v1.35.0-33+37970203ae1a44
```


You should see 2 nodes in `Ready` state.


## Step 6: Clone the Microservices Project

Clone the e-commerce microservices repository:

```bash
git clone https://github.com/poridhioss/E-commerce-Microservices.git
cd E-commerce-Microservices
```

Explore the project structure:

```bash
ls -la
```

You will see directories for each microservice (`user-service`, `product-service`, `order-service`, `inventory-service`), the `nginx` configuration directory, and `docker-compose.yml`.


## Step 7: Build and Push Docker Images to Docker Hub

![Four service Dockerfiles build and push four images to Docker Hub before EKS pulls them.](images/animated/build-push.svg)

Each microservice has its own `Dockerfile`. We need to build Docker images and push them to Docker Hub so that EKS can pull them.

1. Log in to Docker Hub:

    ```bash
    docker login
    ```

    Enter your Docker Hub **username** and **password** when prompted.

2. Build and push the **User Service** image:

    ```bash
    docker build -t <DOCKER_USERNAME>/user-service:latest ./user-service
    docker push <DOCKER_USERNAME>/user-service:latest
    ```

3. Build and push the **Product Service** image:

    ```bash
    docker build -t <DOCKER_USERNAME>/product-service:latest ./product-service
    docker push <DOCKER_USERNAME>/product-service:latest
    ```

4. Build and push the **Order Service** image:

    ```bash
    docker build -t <DOCKER_USERNAME>/order-service:latest ./order-service
    docker push <DOCKER_USERNAME>/order-service:latest
    ```

5. Build and push the **Inventory Service** image:

    ```bash
    docker build -t <DOCKER_USERNAME>/inventory-service:latest ./inventory-service
    docker push <DOCKER_USERNAME>/inventory-service:latest
    ```

> **Note:** Replace `<DOCKER_USERNAME>` with your actual Docker Hub username throughout this lab. The Nginx gateway uses the official `nginx:latest` image directly, so no custom build is needed.


## Step 8: Create Kubernetes Namespace

Create a dedicated namespace to isolate all e-commerce resources:

```bash
kubectl create namespace ecommerce
```

Verify the namespace was created:

```bash
kubectl get namespaces
```


## Step 9: Create Secrets and ConfigMaps

Before deploying any workloads, we need to create two configuration resources that all services will reference:

- **Secret (`db-secrets`)** — Stores PostgreSQL credentials (`POSTGRES_USER` and `POSTGRES_PASSWORD`) as base64-encoded values. Secrets are used instead of plain ConfigMaps for sensitive data, and Kubernetes keeps them encrypted at rest. Both PostgreSQL deployments will reference these credentials via `secretKeyRef`.

- **ConfigMap (`app-config`)** — Stores all non-sensitive application configuration in a single centralized resource: database connection URLs, MongoDB URIs, inter-service URLs (e.g., `http://user-service:8003/api/v1`), JWT settings, API prefixes, port numbers, and retry configuration. Each microservice deployment will pick the specific keys it needs via `configMapKeyRef`, keeping the pod specs clean and the configuration easy to update in one place.

Create a `k8s` directory in the project root to store all Kubernetes manifests:

```bash
mkdir -p k8s
```

### Database Secrets

Create the secrets manifest for PostgreSQL credentials:

```bash
cat <<'EOF' > k8s/db-secrets.yaml
apiVersion: v1
kind: Secret
metadata:
  name: db-secrets
  namespace: ecommerce
type: Opaque
data:
  POSTGRES_USER: cG9zdGdyZXM=
  POSTGRES_PASSWORD: cG9zdGdyZXM=
EOF
```

The values are base64-encoded (`postgres` → `cG9zdGdyZXM=`). You can verify with:

```bash
echo -n "postgres" | base64
```

### Application ConfigMap

Create the ConfigMap for application-level configuration:

```bash
cat <<'EOF' > k8s/app-configmap.yaml
apiVersion: v1
kind: ConfigMap
metadata:
  name: app-config
  namespace: ecommerce
data:
  # API Configuration
  API_PREFIX: "/api/v1"
  DEBUG: "False"

  # JWT Configuration
  JWT_SECRET_KEY: "your-super-secret-key-here-change-it-in-production"
  JWT_ALGORITHM: "HS256"
  ACCESS_TOKEN_EXPIRE_MINUTES: "30"
  REFRESH_TOKEN_EXPIRE_DAYS: "7"

  # Security
  SECRET_KEY: "your-secret-key-here"
  SECURITY_PASSWORD_SALT: "your-password-salt-change-it"
  SECURITY_PASSWORD_HASH: "bcrypt"

  # PostgreSQL Database URLs
  USER_DATABASE_URL: "postgresql://postgres:postgres@postgres-user:5432/user_db"
  INVENTORY_DATABASE_URL: "postgresql://postgres:postgres@postgres-inventory:5432/inventory_db"

  # MongoDB Configuration
  PRODUCT_MONGODB_URI: "mongodb://mongodb-product:27017"
  PRODUCT_MONGODB_DB: "product_db"
  ORDER_MONGODB_URI: "mongodb://mongodb-order:27017"
  ORDER_MONGODB_DB: "order_db"

  # Service URLs (inter-service communication)
  USER_SERVICE_URL: "http://user-service:8003/api/v1"
  PRODUCT_SERVICE_URL: "http://product-service:8000/api/v1"
  ORDER_SERVICE_URL: "http://order-service:8001/api/v1"
  INVENTORY_SERVICE_URL: "http://inventory-service:8002/api/v1"

  # Inventory Configuration
  LOW_STOCK_THRESHOLD: "5"
  ENABLE_NOTIFICATIONS: "true"

  # Retry Configuration
  MAX_RETRIES: "3"
  RETRY_DELAY: "1"

  # Ports
  USER_SERVICE_PORT: "8003"
  PRODUCT_SERVICE_PORT: "8000"
  ORDER_SERVICE_PORT: "8001"
  INVENTORY_SERVICE_PORT: "8002"
EOF
```

Apply both manifests:

![db-secrets Secret holds PostgreSQL credentials; app-config ConfigMap holds DB URLs, service URLs, JWT and ports for every deployment to read.](images/animated/secrets-config.svg)

```bash
kubectl apply -f k8s/db-secrets.yaml
kubectl apply -f k8s/app-configmap.yaml
```

Verify they were created:

```bash
kubectl get secrets -n ecommerce
kubectl get configmaps -n ecommerce
```


## Step 10: Deploy Databases

Each database gets its own manifest file containing two Kubernetes resources:

- **Deployment** — Runs a single replica of the database container (`postgres:13` for PostgreSQL, `mongo:5.0` for MongoDB). PostgreSQL deployments pull credentials from the `db-secrets` Secret and set the database name via an environment variable (`POSTGRES_DB`). MongoDB deployments set `MONGO_INITDB_DATABASE` to create the initial database. All databases mount an `emptyDir` volume for data storage and include a readiness probe — PostgreSQL uses `pg_isready` and MongoDB uses `mongo --eval "db.adminCommand('ping')"` — to ensure the database is accepting connections before dependent services start.

- **Service (ClusterIP)** — Exposes each database internally within the cluster on its standard port (5432 for PostgreSQL, 27017 for MongoDB). The Service names (`postgres-user`, `postgres-inventory`, `mongodb-product`, `mongodb-order`) match the Docker Compose service names exactly, so the application environment variables work without any changes.

### PostgreSQL for User Service

```bash
cat <<'EOF' > k8s/postgres-user.yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: postgres-user
  namespace: ecommerce
  labels:
    app: postgres-user
spec:
  replicas: 1
  selector:
    matchLabels:
      app: postgres-user
  template:
    metadata:
      labels:
        app: postgres-user
    spec:
      containers:
        - name: postgres
          image: postgres:13
          ports:
            - containerPort: 5432
          env:
            - name: POSTGRES_USER
              valueFrom:
                secretKeyRef:
                  name: db-secrets
                  key: POSTGRES_USER
            - name: POSTGRES_PASSWORD
              valueFrom:
                secretKeyRef:
                  name: db-secrets
                  key: POSTGRES_PASSWORD
            - name: POSTGRES_DB
              value: "user_db"
          volumeMounts:
            - name: postgres-user-storage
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
                - user_db
            initialDelaySeconds: 10
            periodSeconds: 10
      volumes:
        - name: postgres-user-storage
          emptyDir: {}
---
apiVersion: v1
kind: Service
metadata:
  name: postgres-user
  namespace: ecommerce
spec:
  selector:
    app: postgres-user
  ports:
    - port: 5432
      targetPort: 5432
  type: ClusterIP
EOF
```

### PostgreSQL for Inventory Service

```bash
cat <<'EOF' > k8s/postgres-inventory.yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: postgres-inventory
  namespace: ecommerce
  labels:
    app: postgres-inventory
spec:
  replicas: 1
  selector:
    matchLabels:
      app: postgres-inventory
  template:
    metadata:
      labels:
        app: postgres-inventory
    spec:
      containers:
        - name: postgres
          image: postgres:13
          ports:
            - containerPort: 5432
          env:
            - name: POSTGRES_USER
              valueFrom:
                secretKeyRef:
                  name: db-secrets
                  key: POSTGRES_USER
            - name: POSTGRES_PASSWORD
              valueFrom:
                secretKeyRef:
                  name: db-secrets
                  key: POSTGRES_PASSWORD
            - name: POSTGRES_DB
              value: "inventory_db"
          volumeMounts:
            - name: postgres-inventory-storage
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
                - inventory_db
            initialDelaySeconds: 10
            periodSeconds: 10
      volumes:
        - name: postgres-inventory-storage
          emptyDir: {}
---
apiVersion: v1
kind: Service
metadata:
  name: postgres-inventory
  namespace: ecommerce
spec:
  selector:
    app: postgres-inventory
  ports:
    - port: 5432
      targetPort: 5432
  type: ClusterIP
EOF
```

### MongoDB for Product Service

```bash
cat <<'EOF' > k8s/mongodb-product.yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: mongodb-product
  namespace: ecommerce
  labels:
    app: mongodb-product
spec:
  replicas: 1
  selector:
    matchLabels:
      app: mongodb-product
  template:
    metadata:
      labels:
        app: mongodb-product
    spec:
      containers:
        - name: mongodb
          image: mongo:5.0
          ports:
            - containerPort: 27017
          env:
            - name: MONGO_INITDB_DATABASE
              value: "product_db"
          volumeMounts:
            - name: mongodb-product-storage
              mountPath: /data/db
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
                - mongo
                - --eval
                - "db.adminCommand('ping')"
            initialDelaySeconds: 10
            periodSeconds: 10
      volumes:
        - name: mongodb-product-storage
          emptyDir: {}
---
apiVersion: v1
kind: Service
metadata:
  name: mongodb-product
  namespace: ecommerce
spec:
  selector:
    app: mongodb-product
  ports:
    - port: 27017
      targetPort: 27017
  type: ClusterIP
EOF
```

### MongoDB for Order Service

```bash
cat <<'EOF' > k8s/mongodb-order.yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: mongodb-order
  namespace: ecommerce
  labels:
    app: mongodb-order
spec:
  replicas: 1
  selector:
    matchLabels:
      app: mongodb-order
  template:
    metadata:
      labels:
        app: mongodb-order
    spec:
      containers:
        - name: mongodb
          image: mongo:5.0
          ports:
            - containerPort: 27017
          env:
            - name: MONGO_INITDB_DATABASE
              value: "order_db"
          volumeMounts:
            - name: mongodb-order-storage
              mountPath: /data/db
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
                - mongo
                - --eval
                - "db.adminCommand('ping')"
            initialDelaySeconds: 10
            periodSeconds: 10
      volumes:
        - name: mongodb-order-storage
          emptyDir: {}
---
apiVersion: v1
kind: Service
metadata:
  name: mongodb-order
  namespace: ecommerce
spec:
  selector:
    app: mongodb-order
  ports:
    - port: 27017
      targetPort: 27017
  type: ClusterIP
EOF
```

### Deploy All Databases

Apply all database manifests:

```bash
kubectl apply -f k8s/postgres-user.yaml
kubectl apply -f k8s/postgres-inventory.yaml
kubectl apply -f k8s/mongodb-product.yaml
kubectl apply -f k8s/mongodb-order.yaml
```

Wait for all database pods to be running:

```bash
kubectl get pods -n ecommerce -w
```

All 4 database pods should show `1/1 Running` before proceeding. Press `Ctrl+C` to exit the watch once all pods are ready.

![Ecommerce namespace stack: four database pods below, four application services with two replicas each.](images/animated/deploy-stack.svg)

```bash
kubectl get pods -n ecommerce
```

Expected output:

```
NAME                                  READY   STATUS    RESTARTS   AGE
mongodb-order-xxxxx-xxxxx             1/1     Running   0          1m
mongodb-product-xxxxx-xxxxx           1/1     Running   0          1m
postgres-inventory-xxxxx-xxxxx        1/1     Running   0          1m
postgres-user-xxxxx-xxxxx             1/1     Running   0          1m
```


## Step 11: Deploy Application Microservices

Each microservice gets its own manifest file containing two Kubernetes resources:

- **Deployment** — Runs 2 replicas of each service for high availability. Each container pulls its Docker image from Docker Hub (`<DOCKER_USERNAME>/<service-name>:latest`) and gets its configuration from the `app-config` ConfigMap via `configMapKeyRef` — database URLs, inter-service URLs, JWT settings, and other config are injected as environment variables. All deployments include resource requests/limits (128Mi-256Mi memory, 100m-250m CPU), a liveness probe that restarts the container if `/health` stops responding, and a readiness probe that removes the pod from service endpoints until it's ready to handle traffic.

- **Service (ClusterIP)** — Exposes each microservice internally on its application port (8003 for user-service, 8000 for product-service, 8001 for order-service, 8002 for inventory-service). These Service names match the Docker Compose names, so the inter-service URLs in the ConfigMap (e.g., `http://product-service:8000/api/v1`) resolve correctly via Kubernetes DNS.

### User Service

```bash
cat <<'EOF' > k8s/user-service.yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: user-service
  namespace: ecommerce
  labels:
    app: user-service
spec:
  replicas: 2
  selector:
    matchLabels:
      app: user-service
  template:
    metadata:
      labels:
        app: user-service
    spec:
      containers:
        - name: user-service
          image: <DOCKER_USERNAME>/user-service:latest
          ports:
            - containerPort: 8003
          env:
            - name: DATABASE_URL
              valueFrom:
                configMapKeyRef:
                  name: app-config
                  key: USER_DATABASE_URL
            - name: API_PREFIX
              valueFrom:
                configMapKeyRef:
                  name: app-config
                  key: API_PREFIX
            - name: DEBUG
              valueFrom:
                configMapKeyRef:
                  name: app-config
                  key: DEBUG
            - name: PORT
              valueFrom:
                configMapKeyRef:
                  name: app-config
                  key: USER_SERVICE_PORT
            - name: JWT_SECRET_KEY
              valueFrom:
                configMapKeyRef:
                  name: app-config
                  key: JWT_SECRET_KEY
            - name: JWT_ALGORITHM
              valueFrom:
                configMapKeyRef:
                  name: app-config
                  key: JWT_ALGORITHM
            - name: ACCESS_TOKEN_EXPIRE_MINUTES
              valueFrom:
                configMapKeyRef:
                  name: app-config
                  key: ACCESS_TOKEN_EXPIRE_MINUTES
            - name: REFRESH_TOKEN_EXPIRE_DAYS
              valueFrom:
                configMapKeyRef:
                  name: app-config
                  key: REFRESH_TOKEN_EXPIRE_DAYS
            - name: SECRET_KEY
              valueFrom:
                configMapKeyRef:
                  name: app-config
                  key: SECRET_KEY
            - name: SECURITY_PASSWORD_SALT
              valueFrom:
                configMapKeyRef:
                  name: app-config
                  key: SECURITY_PASSWORD_SALT
            - name: SECURITY_PASSWORD_HASH
              valueFrom:
                configMapKeyRef:
                  name: app-config
                  key: SECURITY_PASSWORD_HASH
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
              port: 8003
            initialDelaySeconds: 40
            periodSeconds: 30
            timeoutSeconds: 10
          readinessProbe:
            httpGet:
              path: /health
              port: 8003
            initialDelaySeconds: 20
            periodSeconds: 10
            timeoutSeconds: 5
---
apiVersion: v1
kind: Service
metadata:
  name: user-service
  namespace: ecommerce
spec:
  selector:
    app: user-service
  ports:
    - port: 8003
      targetPort: 8003
  type: ClusterIP
EOF
```

> **Important:** Replace `<DOCKER_USERNAME>` with your actual Docker Hub username in the `image` field.

### Product Service

```bash
cat <<'EOF' > k8s/product-service.yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: product-service
  namespace: ecommerce
  labels:
    app: product-service
spec:
  replicas: 2
  selector:
    matchLabels:
      app: product-service
  template:
    metadata:
      labels:
        app: product-service
    spec:
      containers:
        - name: product-service
          image: <DOCKER_USERNAME>/product-service:latest
          ports:
            - containerPort: 8000
          env:
            - name: MONGODB_URI
              valueFrom:
                configMapKeyRef:
                  name: app-config
                  key: PRODUCT_MONGODB_URI
            - name: MONGODB_DB
              valueFrom:
                configMapKeyRef:
                  name: app-config
                  key: PRODUCT_MONGODB_DB
            - name: API_PREFIX
              valueFrom:
                configMapKeyRef:
                  name: app-config
                  key: API_PREFIX
            - name: DEBUG
              valueFrom:
                configMapKeyRef:
                  name: app-config
                  key: DEBUG
            - name: SECRET_KEY
              valueFrom:
                configMapKeyRef:
                  name: app-config
                  key: SECRET_KEY
            - name: INVENTORY_SERVICE_URL
              valueFrom:
                configMapKeyRef:
                  name: app-config
                  key: INVENTORY_SERVICE_URL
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
              port: 8000
            initialDelaySeconds: 40
            periodSeconds: 30
            timeoutSeconds: 10
          readinessProbe:
            httpGet:
              path: /health
              port: 8000
            initialDelaySeconds: 20
            periodSeconds: 10
            timeoutSeconds: 5
---
apiVersion: v1
kind: Service
metadata:
  name: product-service
  namespace: ecommerce
spec:
  selector:
    app: product-service
  ports:
    - port: 8000
      targetPort: 8000
  type: ClusterIP
EOF
```

### Order Service

```bash
cat <<'EOF' > k8s/order-service.yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: order-service
  namespace: ecommerce
  labels:
    app: order-service
spec:
  replicas: 2
  selector:
    matchLabels:
      app: order-service
  template:
    metadata:
      labels:
        app: order-service
    spec:
      containers:
        - name: order-service
          image: <DOCKER_USERNAME>/order-service:latest
          ports:
            - containerPort: 8001
          env:
            - name: MONGODB_URI
              valueFrom:
                configMapKeyRef:
                  name: app-config
                  key: ORDER_MONGODB_URI
            - name: MONGODB_DB
              valueFrom:
                configMapKeyRef:
                  name: app-config
                  key: ORDER_MONGODB_DB
            - name: API_PREFIX
              valueFrom:
                configMapKeyRef:
                  name: app-config
                  key: API_PREFIX
            - name: DEBUG
              valueFrom:
                configMapKeyRef:
                  name: app-config
                  key: DEBUG
            - name: PORT
              valueFrom:
                configMapKeyRef:
                  name: app-config
                  key: ORDER_SERVICE_PORT
            - name: SECRET_KEY
              valueFrom:
                configMapKeyRef:
                  name: app-config
                  key: SECRET_KEY
            - name: USER_SERVICE_URL
              valueFrom:
                configMapKeyRef:
                  name: app-config
                  key: USER_SERVICE_URL
            - name: PRODUCT_SERVICE_URL
              valueFrom:
                configMapKeyRef:
                  name: app-config
                  key: PRODUCT_SERVICE_URL
            - name: INVENTORY_SERVICE_URL
              valueFrom:
                configMapKeyRef:
                  name: app-config
                  key: INVENTORY_SERVICE_URL
            - name: MAX_RETRIES
              valueFrom:
                configMapKeyRef:
                  name: app-config
                  key: MAX_RETRIES
            - name: RETRY_DELAY
              valueFrom:
                configMapKeyRef:
                  name: app-config
                  key: RETRY_DELAY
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
              port: 8001
            initialDelaySeconds: 40
            periodSeconds: 30
            timeoutSeconds: 10
          readinessProbe:
            httpGet:
              path: /health
              port: 8001
            initialDelaySeconds: 20
            periodSeconds: 10
            timeoutSeconds: 5
---
apiVersion: v1
kind: Service
metadata:
  name: order-service
  namespace: ecommerce
spec:
  selector:
    app: order-service
  ports:
    - port: 8001
      targetPort: 8001
  type: ClusterIP
EOF
```

### Inventory Service

```bash
cat <<'EOF' > k8s/inventory-service.yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: inventory-service
  namespace: ecommerce
  labels:
    app: inventory-service
spec:
  replicas: 2
  selector:
    matchLabels:
      app: inventory-service
  template:
    metadata:
      labels:
        app: inventory-service
    spec:
      containers:
        - name: inventory-service
          image: <DOCKER_USERNAME>/inventory-service:latest
          ports:
            - containerPort: 8002
          env:
            - name: DATABASE_URL
              valueFrom:
                configMapKeyRef:
                  name: app-config
                  key: INVENTORY_DATABASE_URL
            - name: API_PREFIX
              valueFrom:
                configMapKeyRef:
                  name: app-config
                  key: API_PREFIX
            - name: DEBUG
              valueFrom:
                configMapKeyRef:
                  name: app-config
                  key: DEBUG
            - name: PORT
              valueFrom:
                configMapKeyRef:
                  name: app-config
                  key: INVENTORY_SERVICE_PORT
            - name: SECRET_KEY
              valueFrom:
                configMapKeyRef:
                  name: app-config
                  key: SECRET_KEY
            - name: PRODUCT_SERVICE_URL
              valueFrom:
                configMapKeyRef:
                  name: app-config
                  key: PRODUCT_SERVICE_URL
            - name: LOW_STOCK_THRESHOLD
              valueFrom:
                configMapKeyRef:
                  name: app-config
                  key: LOW_STOCK_THRESHOLD
            - name: ENABLE_NOTIFICATIONS
              valueFrom:
                configMapKeyRef:
                  name: app-config
                  key: ENABLE_NOTIFICATIONS
            - name: MAX_RETRIES
              valueFrom:
                configMapKeyRef:
                  name: app-config
                  key: MAX_RETRIES
            - name: RETRY_DELAY
              valueFrom:
                configMapKeyRef:
                  name: app-config
                  key: RETRY_DELAY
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
              port: 8002
            initialDelaySeconds: 40
            periodSeconds: 30
            timeoutSeconds: 10
          readinessProbe:
            httpGet:
              path: /health
              port: 8002
            initialDelaySeconds: 20
            periodSeconds: 10
            timeoutSeconds: 5
---
apiVersion: v1
kind: Service
metadata:
  name: inventory-service
  namespace: ecommerce
spec:
  selector:
    app: inventory-service
  ports:
    - port: 8002
      targetPort: 8002
  type: ClusterIP
EOF
```

### Deploy All Application Services

Apply all application manifests:

```bash
kubectl apply -f k8s/user-service.yaml
kubectl apply -f k8s/product-service.yaml
kubectl apply -f k8s/order-service.yaml
kubectl apply -f k8s/inventory-service.yaml
```

> **Reminder:** Before applying, edit each YAML file and replace `<DOCKER_USERNAME>` with your actual Docker Hub username.

Monitor the deployment:

```bash
kubectl get pods -n ecommerce -w
```

Wait until all application pods show `1/1 Running`. Press `Ctrl+C` to exit the watch.


## Step 12: Deploy Nginx API Gateway

The Nginx API gateway is the single entry point for all external traffic. It requires three Kubernetes resources across two manifest files:

- **ConfigMap (`nginx-config`)** — Contains two Nginx configuration files: `nginx.conf` (the main Nginx config with worker processes, logging, and mime types) and `default.conf` (the server block that defines URL-based routing rules). The `default.conf` routes requests by path prefix — `/api/v1/products` to product-service:8000, `/api/v1/orders` to order-service:8001, `/api/v1/inventory` to inventory-service:8002, `/api/v1/auth` and `/api/v1/users` to user-service:8003 — and provides a `/health` endpoint that returns a JSON status directly from Nginx without hitting any backend.

- **Deployment** — Runs a single replica of the official `nginx:latest` image. Instead of building a custom Nginx image, it mounts both config files from the ConfigMap using `subPath` volume mounts at `/etc/nginx/nginx.conf` and `/etc/nginx/conf.d/default.conf`. This approach is Kubernetes-native — configuration changes only require updating the ConfigMap and restarting the pod, not rebuilding an image. Includes liveness and readiness probes on the `/health` endpoint.

- **Service (LoadBalancer)** — The only externally-exposed service in the entire deployment. Unlike all other services which use ClusterIP, this one uses type `LoadBalancer` to provision an AWS Elastic Load Balancer that accepts traffic from the internet on port 80 and forwards it to the Nginx pods.

### Nginx ConfigMap

#### Nginx Gateway Routing

![](https://raw.githubusercontent.com/poridhiEng/lab-asset/6abad5dc1849f30d34fc7e398bde086055d599c8/AWS%20EKS%20Labs/Lab%2007/images/3.svg)

Create a ConfigMap containing the Nginx configuration files:

```bash
cat <<'EOF' > k8s/nginx-configmap.yaml
apiVersion: v1
kind: ConfigMap
metadata:
  name: nginx-config
  namespace: ecommerce
data:
  nginx.conf: |
    user nginx;
    worker_processes auto;
    error_log /var/log/nginx/error.log warn;
    pid /var/run/nginx.pid;

    events {
        worker_connections 1024;
    }

    http {
        include /etc/nginx/mime.types;
        default_type application/octet-stream;

        log_format main '$remote_addr - $remote_user [$time_local] "$request" '
                        '$status $body_bytes_sent "$http_referer" '
                        '"$http_user_agent" "$http_x_forwarded_for"';

        access_log /var/log/nginx/access.log main;

        sendfile on;
        keepalive_timeout 65;

        include /etc/nginx/conf.d/*.conf;
    }

  default.conf: |
    server {
        listen 80;
        server_name localhost;

        # Product Service
        location /api/v1/products {
            proxy_pass http://product-service:8000;
            proxy_set_header Host $host;
            proxy_set_header X-Real-IP $remote_addr;
            proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        }

        # Order Service
        location /api/v1/orders {
            proxy_pass http://order-service:8001;
            proxy_set_header Host $host;
            proxy_set_header X-Real-IP $remote_addr;
            proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        }

        # Inventory Service
        location /api/v1/inventory {
            proxy_pass http://inventory-service:8002;
            proxy_set_header Host $host;
            proxy_set_header X-Real-IP $remote_addr;
            proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        }

        # User Service - Auth
        location /api/v1/auth {
            proxy_pass http://user-service:8003;
            proxy_set_header Host $host;
            proxy_set_header X-Real-IP $remote_addr;
            proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        }

        # User Service - Users
        location /api/v1/users {
            proxy_pass http://user-service:8003;
            proxy_set_header Host $host;
            proxy_set_header X-Real-IP $remote_addr;
            proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        }

        # Health check endpoint for the gateway
        location /health {
            return 200 '{"status":"ok","service":"api-gateway"}';
            add_header Content-Type application/json;
        }
    }
EOF
```

### Nginx Gateway Deployment and LoadBalancer Service

```bash
cat <<'EOF' > k8s/nginx-gateway.yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: nginx-gateway
  namespace: ecommerce
  labels:
    app: nginx-gateway
spec:
  replicas: 1
  selector:
    matchLabels:
      app: nginx-gateway
  template:
    metadata:
      labels:
        app: nginx-gateway
    spec:
      containers:
        - name: nginx
          image: nginx:latest
          ports:
            - containerPort: 80
          volumeMounts:
            - name: nginx-conf
              mountPath: /etc/nginx/nginx.conf
              subPath: nginx.conf
            - name: nginx-conf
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
        - name: nginx-conf
          configMap:
            name: nginx-config
---
apiVersion: v1
kind: Service
metadata:
  name: nginx-gateway
  namespace: ecommerce
spec:
  selector:
    app: nginx-gateway
  ports:
    - port: 80
      targetPort: 80
  type: LoadBalancer
EOF
```

### Deploy the Nginx Gateway

```bash
kubectl apply -f k8s/nginx-configmap.yaml
kubectl apply -f k8s/nginx-gateway.yaml
```

Wait for the LoadBalancer to get an external IP:

```bash
kubectl get svc nginx-gateway -n ecommerce
```

It may take 2-3 minutes for the `EXTERNAL-IP` to change from `<pending>` to an actual hostname. 

Save the external IP for testing:

```bash
export GATEWAY_URL=$(kubectl get svc nginx-gateway -n ecommerce -o jsonpath='{.status.loadBalancer.ingress[0].hostname}')
echo "Gateway URL: http://$GATEWAY_URL"
```


### Network Topology

![](https://raw.githubusercontent.com/poridhiEng/lab-asset/6abad5dc1849f30d34fc7e398bde086055d599c8/AWS%20EKS%20Labs/Lab%2007/images/2.svg)

![Nginx default.conf routes /products, /orders, /inventory and /auth|users prefixes to the matching service ports.](images/animated/gateway-routing.svg)


## Step 13: Verify the Deployment

Check all resources in the `ecommerce` namespace:

```bash
kubectl get all -n ecommerce
```

You should see:
- **13 pods** — 4 databases + 4 application services (2 replicas each = 8) + 1 nginx gateway
- **9 services** — 4 database ClusterIP + 4 application ClusterIP + 1 nginx LoadBalancer
- **9 deployments** — all showing READY

Test the gateway health endpoint:

```bash
curl http://$GATEWAY_URL/health
```

Expected response:

```json
{"status":"ok","service":"api-gateway"}
```


Or, open it in the browser: 

![alt text](https://raw.githubusercontent.com/poridhiEng/lab-asset/6abad5dc1849f30d34fc7e398bde086055d599c8/AWS%20EKS%20Labs/Lab%2007/images/image.png)

Install `jq` to make JSON output more readable:

```bash
apt-get update && apt-get install -y jq
```


## Step 14: Test the Microservices

Now let's test the full e-commerce workflow. The testing flow covers user registration, product creation (with automatic inventory), placing orders, and verifying inventory changes.

### 1. Register a New User

```bash
curl -X POST "http://$GATEWAY_URL/api/v1/auth/register" \
  -H "Content-Type: application/json" \
  -d '{
    "email": "customer@example.com",
    "password": "Password123",
    "first_name": "Example",
    "last_name": "Customer",
    "phone": "555-123-4567"
  }' | jq .
```

You should receive a response with the created user details including `id`, `email`, and `is_active: true`.

### 2. Login and Get JWT Token

Note that login uses `application/x-www-form-urlencoded` format with a `username` field (which takes the email):

```bash
curl -X POST "http://$GATEWAY_URL/api/v1/auth/login" \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "username=customer@example.com&password=Password123" | jq .
```

Expected response:

```json
{
  "access_token": "eyJhbGciOiJS...",
  "refresh_token": "eyJhbGciOiJS...",
  "token_type": "bearer"
}
```

Save the `access_token` for subsequent requests:

```bash
export TOKEN="<access_token_from_response>"
```

### 3. Verify Authentication

```bash
curl -X GET "http://$GATEWAY_URL/api/v1/users/me" \
  -H "Authorization: Bearer $TOKEN" | jq .
```

![Auth flow: register, login for a JWT, send Bearer token, gateway verifies it.](images/animated/auth-flow.svg)

### 4. Add a Shipping Address

```bash
curl -X POST "http://$GATEWAY_URL/api/v1/users/me/addresses" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "line1": "123 Example Street",
    "line2": "Apt 4B",
    "city": "Example City",
    "state": "EX",
    "postal_code": "12345",
    "country": "Example Country",
    "is_default": true
  }' | jq .
```

### 5. Create Products

Creating a product automatically creates an inventory record. Create a smartphone:

```bash
curl -X POST "http://$GATEWAY_URL/api/v1/products/" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Premium Smartphone",
    "description": "Latest model with high-end camera and long battery life",
    "category": "Electronics",
    "price": 899.99,
    "quantity": 50
  }' | jq .
```

Save the `_id` from the response:

```bash
export PRODUCT_ID_1="<_id_from_response>"
```

Create a second product — wireless headphones:

```bash
curl -X POST "http://$GATEWAY_URL/api/v1/products/" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Wireless Noise-Cancelling Headphones",
    "description": "Premium headphones with active noise cancellation",
    "category": "Audio",
    "price": 249.99,
    "quantity": 100
  }' | jq .
```

```bash
export PRODUCT_ID_2="<_id_from_response>"
```

### 6. Browse Products and Verify Inventory

List all products:

```bash
curl -X GET "http://$GATEWAY_URL/api/v1/products/" \
  -H "Authorization: Bearer $TOKEN" | jq .
```

Verify inventory was automatically created for a product:

```bash
curl -X GET "http://$GATEWAY_URL/api/v1/inventory/$PRODUCT_ID_1" \
  -H "Authorization: Bearer $TOKEN" | jq .
```

You should see `available_quantity: 50` and `reserved_quantity: 0`.

### 7. Get User ID for Orders

```bash
curl -X GET "http://$GATEWAY_URL/api/v1/users/me" \
  -H "Authorization: Bearer $TOKEN" | jq .
```

Save the user `id`:

```bash
export USER_ID="<id_from_response>"
```

### 8. Place an Order

```bash
curl -X POST "http://$GATEWAY_URL/api/v1/orders/" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "user_id": "'$USER_ID'",
    "items": [
      {
        "product_id": "'$PRODUCT_ID_1'",
        "quantity": 1,
        "price": 899.99
      }
    ],
    "shipping_address": {
      "line1": "123 Example Street",
      "line2": "Apt 4B",
      "city": "Example City",
      "state": "EX",
      "postal_code": "12345",
      "country": "Example Country"
    }
  }' | jq .
```

Save the order `_id`:

```bash
export ORDER_ID="<_id_from_response>"
```

### 9. View Order Details

```bash
curl -X GET "http://$GATEWAY_URL/api/v1/orders/$ORDER_ID" \
  -H "Authorization: Bearer $TOKEN" | jq .
```

![Order flow: client through gateway to order service, inventory checks and decrements stock, both write their own databases.](images/animated/order-flow.svg)

### 10. Update Order Status

```bash
curl -X PUT "http://$GATEWAY_URL/api/v1/orders/$ORDER_ID/status" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"status": "paid"}' | jq .
```

The order status should change from `pending` to `paid`.

### 11. Verify Inventory After Order

```bash
curl -X GET "http://$GATEWAY_URL/api/v1/inventory/$PRODUCT_ID_1" \
  -H "Authorization: Bearer $TOKEN" | jq .
```

You should see `available_quantity: 49` and `reserved_quantity: 1`, confirming that placing the order decremented the available stock.

This confirms that all microservices are communicating correctly:
- **User Service** handled registration, authentication, and address management
- **Product Service** created products and triggered automatic inventory creation
- **Inventory Service** managed stock levels and updated quantities on order placement
- **Order Service** coordinated with User, Product, and Inventory services to process the order


![Build and push, deploy databases and services, gateway routing, then a full order workflow ending with inventory 50 to 49.](images/animated/recap-ecommerce.svg)
## Conclusion

In this lab, you successfully deployed a complete e-commerce microservices application on Amazon EKS. You created Kubernetes manifests from scratch for 9 services — including 4 FastAPI microservices, 4 databases (PostgreSQL and MongoDB), and an Nginx API gateway. You learned how to translate a Docker Compose setup into Kubernetes resources using Deployments, Services, ConfigMaps, Secrets, and PersistentVolumeClaims. The application demonstrated real-world patterns like API gateway routing, inter-service communication, polyglot persistence, and JWT-based authentication — all running on a managed Kubernetes cluster in the cloud.
