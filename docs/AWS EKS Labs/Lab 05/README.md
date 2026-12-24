# EKS with AWS Load Balancers: Network Load Balancer

> **Animated diagrams:** dark-theme animated figures are embedded at each step below (in `images/animated/`); original screenshots are kept where they add proof.

In this lab, we will set up an Amazon EKS (Elastic Kubernetes Service) cluster and expose an Apache HTTP Server using a Network Load Balancer (NLB). This exercise will demonstrate how to deploy a containerized Apache application to EKS and make it accessible through an NLB, which is ideal for handling high-volume TCP traffic with minimal latency.

## **Task Description**

In this lab, we will:

1. Create an EKS Cluster
2. Create a Node Group
3. Deploy an Apache HTTP Server on EKS
4. Expose the Apache Server Using Network Load Balancer
5. Test the Deployment

## Overall Architecture

![](https://raw.githubusercontent.com/poridhiEng/lab-asset/refs/heads/main/AWS%20EKS%20Labs/Lab%2005/images/nlb.svg)

![Browser traffic enters the Layer 4 Network Load Balancer with static IP and health checks, forwarded to healthy Apache pods.](images/animated/nlb-arch.svg)

The Network Load Balancer (NLB) distributes TCP/UDP traffic across multiple targets, such as Apache servers in an EKS cluster, ensuring high availability and low latency. It operates at Layer 4, providing static IP addresses, automatic scaling, and health checks to route traffic only to healthy instances. Ideal for high-performance applications needing fixed IPs and secure private connectivity, the NLB helps maintain consistent traffic distribution and scalability.

## Prerequisites

**1. Install `eksctl` (if not already installed):**

- Download eksctl

  ```sh
  curl --silent --location "https://github.com/weaveworks/eksctl/releases/latest/download/eksctl_$(uname -s)_amd64.tar.gz" | tar xz -C /tmp
  ```

- Move eksctl to `/usr/local/bin`

  ```sh
  sudo mv /tmp/eksctl /usr/local/bin
  ```

- Verify the Installation

  ```sh
  eksctl version
  ```
  
**2. Install `kubectl` (if not already installed):**

- Download the kubectl Binary

  ```sh
  curl -LO "https://dl.k8s.io/release/$(curl -L -s https://dl.k8s.io/release/stable.txt)/bin/linux/amd64/kubectl"
  ```
- Make the Binary Executable and Move the kubectl binary to `/usr/local/bin`

  ```sh
  chmod +x kubectl
  sudo mv kubectl /usr/local/bin/
  ```

- Verify the Installation

  ```sh
  kubectl version --client
  ```

**3. Install `aws cli` (if not already installed):**

- Download the AWS CLI Installer

  ```bash
  curl "https://awscli.amazonaws.com/awscli-exe-linux-x86_64.zip" -o "awscliv2.zip"
  ```

- Unzip the Installer

  ```bash
  unzip awscliv2.zip
  ```

- Run the Installer and Verify the Installation

  ```bash
  sudo ./aws/install
  aws --version
  ```

**4. Configure the AWS CLI**

- Configure AWS CLI. You will be prompted to enter your AWS Access Key ID, Secret Access Key, default region, and output format.

  ```sh
  aws configure
  ```

  Provide access-key, secret-key, region(`ap-southeast-1`). 

## Step by step guide

### Step 01: Create an EKS Cluster Without a Node Group

1. **Create an EKS Cluster Without a Node Group:**

   Execute the following command to create an EKS cluster:

   ```bash
   eksctl create cluster \
   --name lab-05-cluster \
   --version 1.34 \
   --region ap-southeast-1 \
   --zones ap-southeast-1a,ap-southeast-1b \
   --without-nodegroup
   ```

   - **Name**: Specifies the name of your EKS cluster (`lab-05-cluster`).
   - **Version**: Kubernetes version to use (`1.34`).
   - **Region**: AWS region (`ap-southeast-1`).
   - **Zones**: Availability zones to be used (`ap-southeast-1a`, `ap-southeast-1b`).
   - **Without Node Group**: Creates the cluster without any associated node groups.


2. **Monitor the Creation:**

   - The command will initiate the creation of the necessary VPC components, such as subnets, route tables, and NAT gateways, along with the EKS control plane. It may take a few minutes `(8-10 minutes)` to complete.
   - If the creation is successful, you will see messages indicating that the cluster has been successfully created.

      ![alt text](https://raw.githubusercontent.com/poridhiEng/lab-asset/refs/heads/main/AWS%20EKS%20Labs/Lab%2005/images/image.png)

   - Go to the AWS management console, check out the created resources (VPC and resource map): 

      ![alt text](https://raw.githubusercontent.com/poridhiEng/lab-asset/refs/heads/main/AWS%20EKS%20Labs/Lab%2005/images/image-1.png)

      ![alt text](https://raw.githubusercontent.com/poridhiEng/lab-asset/refs/heads/main/AWS%20EKS%20Labs/Lab%2005/images/image-2.png)


   - Go to `EKS > Clusters` and check the created cluster

      ![alt text](https://raw.githubusercontent.com/poridhiEng/lab-asset/refs/heads/main/AWS%20EKS%20Labs/Lab%2005/images/image-3.png)

### Step 2: Create NodeGroup Using `eksctl`

After creating the EKS cluster, you can add a node group that will consist of EC2 instances acting as worker nodes. We will follow the following step in our lab.

1. Use the command below to create NodeGroup

    ```bash
    eksctl create nodegroup \
    --cluster=lab-05-cluster \
    --name=eks-node-group \
    --region=ap-southeast-1 \
    --node-type=t3.medium \
    --managed \
    --nodes=2 \
    --nodes-min=1 \
    --nodes-max=2 \
    --node-private-networking
    ```


    This command creates a managed node group named `eks-node-group` in the `lab-05-cluster` Amazon EKS cluster, located in the `ap-southeast-1` AWS region. The node group uses `t3.medium` EC2 instances, with a desired number of 2 nodes. The node group will automatically scale between a minimum of 1 node and a maximum of 2 nodes based on demand.

    ![alt text](https://raw.githubusercontent.com/poridhiEng/lab-asset/refs/heads/main/AWS%20EKS%20Labs/Lab%2005/images/image-4.png)

2. **Wait for Node Group Creation:**
    
    Once created, the node group will automatically join the cluster. You can verify this by checking the Nodes section in the EKS Console:

    ![alt text](https://raw.githubusercontent.com/poridhiEng/lab-asset/refs/heads/main/AWS%20EKS%20Labs/Lab%2005/images/image-5.png)


![Cluster with no nodes runs nothing: eksctl create nodegroup adds Ready EC2 nodes.](images/animated/nodegroup-add.svg)

### Step 03: Update kubeconfig to Connect to Your Cluster

Open a terminal on your local machine and do the following:

- Run the following command to update your kubeconfig file to connect to your cluster:

  ```sh
  aws eks --region ap-southeast-1 update-kubeconfig --name lab-05-cluster
  ```

- Confirm the connection:

  ```sh
  kubectl get nodes
  ```

    ![alt text](https://raw.githubusercontent.com/poridhiEng/lab-asset/refs/heads/main/AWS%20EKS%20Labs/Lab%2005/images/image-6.png)

  You should see the worker nodes in a "Ready" state.

### Step 04: Deploy an Apache HTTP Server on EKS

1. **Create a project directory:**

    ```bash
    mkdir eks-lab-05
    cd eks-lab-05
    ```

2. **Create a `Dockerfile` to Containerize the Apache HTTP Server:**

    ```Dockerfile
    # Use the official Apache HTTP server image from the Docker Hub
    FROM httpd:2.4

    # Copy a custom index.html file to the Apache server directory
    COPY ./index.html /usr/local/apache2/htdocs/
    ```

3. **Create a `index.html` file with some sample content:**

    ```html
    <!DOCTYPE html>
    <html>
    <head>
        <title>Apache HTTP Server</title>
    </head>
    <body>
        <h1>Hello, World!</h1>
        <p>This is a simple Apache HTTP server running on EKS.</p>
    </body>
    </html>
    ```

4. **Create a `Makefile` to build, tag and push the docker image:**

    Make sure to update `<USERNAME>` in the Makefile below and login into `Dockerhub` using `docker login -u <dockerhub-user-name>`. 

    ```Makefile
    # Variables
    DOCKER_USERNAME = <USERNAME>
    IMAGE_NAME = apache-server
    TAG = latest
    
    # Build the Docker image
    build:
        docker build -t $(IMAGE_NAME) .
    
    # Tag the Docker image
    tag:
        docker tag $(IMAGE_NAME):$(TAG) $(DOCKER_USERNAME)/$(IMAGE_NAME):$(TAG)
    
    # Push the Docker image to Docker Hub (or your preferred registry)
    push:
        docker push $(DOCKER_USERNAME)/$(IMAGE_NAME):$(TAG)
    
    # Combined command to build, tag, and push the Docker image
    all: build tag push
    
    # Clean up local images (optional)
    clean:
        docker rmi $(IMAGE_NAME):$(TAG) $(DOCKER_USERNAME)/$(IMAGE_NAME):$(TAG)
    
    .PHONY: build tag push all clean

    ```

    **NOTE:** Make sure to login into `Dockerhub`

![Dockerfile httpd:2.4 copies index.html into the image; make all builds, tags and pushes apache-server to Docker Hub.](images/animated/apache-build.svg)

5. **Run the Makefile command:**

    ```sh
    make all
    ```


6. **Create a Kubernetes Deployment YAML File `apache-deployment.yaml`:**

    ```yaml
    apiVersion: apps/v1
    kind: Deployment
    metadata:
      name: apache-deployment
    spec:
      replicas: 2
      selector:
        matchLabels:
          app: apache-server
      template:
        metadata:
          labels:
            app: apache-server
        spec:
          containers:
          - name: apache-container
            image: minhaz71/apache-server:latest
            ports:
            - containerPort: 80
    ```

    Update the image name to the one you just pushed to dockerhub. 

7. **Apply the Deployment:**

    ```sh
    kubectl apply -f apache-deployment.yaml
    ```

8. **Verify the Deployment:**

![Apache deployment with 2 replicas: both httpd pods Running after apply.](images/animated/deploy-apache.svg)

    ```sh
    kubectl get deployments
    kubectl get pods
    ```

### Step 05: Expose the Apache Server Using a Network Load Balancer

1. **Create a Kubernetes Service YAML File `apache-service-nlb.yaml`:**

    ```yaml
    apiVersion: v1
    kind: Service
    metadata:
      name: apache-service
      annotations:
        service.beta.kubernetes.io/aws-load-balancer-type: "nlb"
    spec:
      selector:
        app: apache-server
      ports:
        - protocol: TCP
          port: 80
          targetPort: 80
      type: LoadBalancer
    ```

    The annotation `service.beta.kubernetes.io/aws-load-balancer-type: "nlb"` tells Kubernetes to provision an AWS Network Load Balancer instead of the default Classic Load Balancer.

2. **Apply the Service Configuration:**

    ```sh
    kubectl apply -f apache-service-nlb.yaml
    ```

3. **Verify the Service:**

    ```sh
    kubectl get services
    ```

  ![alt text](https://raw.githubusercontent.com/poridhiEng/lab-asset/refs/heads/main/AWS%20EKS%20Labs/Lab%2005/images/image-8.png)

![Service annotation aws-load-balancer-type nlb provisions an NLB; describe service shows its DNS ingress.](images/animated/nlb-service.svg)

4. **Wait for the NLB to be provisioned:**

    It may take a few minutes for the NLB to be fully provisioned. You can check the status by running:

    ```sh
    kubectl describe service apache-service
    ```

    Look for the `LoadBalancer Ingress` field to get the NLB DNS name.

![NLB target group uses instance targets: traffic lands on EC2 nodes, which forward to the pod NodePort.](images/animated/nlb-targets.svg)

### Step 06: Test the Deployment

1. **Access the Apache HTTP Server:**

   Open a web browser and navigate to:

   ```
   http://<external-ip-or-dns-name>
   ```

  ![alt text](https://raw.githubusercontent.com/poridhiEng/lab-asset/refs/heads/main/AWS%20EKS%20Labs/Lab%2005/images/image-7.png)

![Browser loads the Apache page through the NLB address; clean up with eksctl delete cluster afterwards.](images/animated/test-cleanup.svg)

2. **Clean Up**

   After completing the lab, clean up your resources:

   ```sh
   eksctl delete cluster --name lab-05-cluster --region ap-southeast-1
   ```


## Conclusion

In this lab, we successfully deployed an Apache HTTP Server on Amazon EKS and exposed it using a Network Load Balancer (NLB). The NLB operates at Layer 4, providing low-latency TCP traffic distribution across our application pods. This setup demonstrates how to leverage AWS load balancing capabilities with Kubernetes to create highly available and scalable web applications.
