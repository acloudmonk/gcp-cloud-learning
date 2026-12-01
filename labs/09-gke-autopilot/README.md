# Module 09 — Deploy a workload on GKE Autopilot

**Time** 45–60 minutes, including cluster creation and deletion

**Goal** Deploy one sample web server, inspect its Kubernetes resources, reach it through a temporary port forward, and delete the lab infrastructure.

A **Deployment** keeps the requested number of Pods running. A **Pod** runs the container. A **Service** gives clients a stable address for the Pods it selects. This lab uses a `ClusterIP` Service, which has an address inside the cluster. GKE Autopilot manages the nodes that run the Pod. [GKE deployment quickstart](https://docs.cloud.google.com/kubernetes-engine/docs/deploy-app-cluster) · [Kubernetes Services](https://kubernetes.io/docs/concepts/services-networking/service/)

## Before you begin

- Review [Lab 03](../03-vpc-compute/README.md) and [Lab 05](../05-cloud-run/README.md). Open this repository in Cloud Shell and use the same Bash tab through setup and cleanup. Check that `kubectl version --client` and `gke-gcloud-auth-plugin --version` work. [Configure cluster access for kubectl](https://docs.cloud.google.com/kubernetes-engine/docs/how-to/cluster-access-for-kubectl)
- Use a dedicated, billing-enabled learning project where you can create and delete GKE, networking, and service account resources, manage the corresponding IAM bindings, and deploy Kubernetes workloads. For a guided environment, use the official GKE learning path. [Start learning about GKE](https://docs.cloud.google.com/kubernetes-engine/docs/learn)
- Review the [project billing guidance](../../docs/roadmap.md#before-provisioning-resources). Cluster management and workload usage can incur charges. Delete the cluster when you finish. [GKE pricing](https://cloud.google.com/kubernetes-engine/pricing)

## 1. Confirm the project and choose resource names

From the repository root, replace `YOUR_LEARNING_PROJECT_ID` and run this block once. Verify the displayed account and project. Keep the generated names for cleanup.

```bash
cd labs/09-gke-autopilot

PROJECT_ID='YOUR_LEARNING_PROJECT_ID'
REGION='us-central1'
LEARNER_EMAIL="$(gcloud auth list --filter=status:ACTIVE --format='value(account)')"
LAB_SUFFIX="$(date +%s)-${RANDOM}"
CLUSTER="lab09-gke-${LAB_SUFFIX}"
NETWORK="lab09-vpc-${LAB_SUFFIX}"
SUBNET="lab09-subnet-${LAB_SUFFIX}"
NODE_ACCOUNT="lab09-node-${LAB_SUFFIX}"
NODE_EMAIL="${NODE_ACCOUNT}@${PROJECT_ID}.iam.gserviceaccount.com"
KUBE_CONFIG="$PWD/.local/${CLUSTER}.kubeconfig"

printf 'Active account: %s\n' "$LEARNER_EMAIL"
gcloud projects describe "$PROJECT_ID" --format='value(projectId)'
```

## 2. Create the lab network and node identity

Create a custom VPC and regional subnet for this cluster. Private Google Access allows the private nodes to reach Google APIs and services, including Artifact Registry. Resolve any errors before moving on. [GKE network isolation](https://docs.cloud.google.com/kubernetes-engine/docs/concepts/network-isolation)

```bash
gcloud services enable container.googleapis.com compute.googleapis.com iam.googleapis.com \
  --project="$PROJECT_ID"
gcloud compute networks create "$NETWORK" --subnet-mode=custom --project="$PROJECT_ID"
gcloud compute networks subnets create "$SUBNET" --network="$NETWORK" \
  --region="$REGION" --range=10.90.0.0/24 --enable-private-ip-google-access \
  --project="$PROJECT_ID"
```

Give the new node identity the documented GKE node role on the project. Grant your signed-in user permission to attach this one account to the cluster. [GKE node service accounts](https://docs.cloud.google.com/kubernetes-engine/docs/how-to/creating-an-autopilot-cluster)

```bash
gcloud iam service-accounts create "$NODE_ACCOUNT" --display-name='Module 09 GKE nodes' \
  --project="$PROJECT_ID"
gcloud projects add-iam-policy-binding "$PROJECT_ID" --member="serviceAccount:${NODE_EMAIL}" \
  --role='roles/container.defaultNodeServiceAccount' --condition=None
gcloud iam service-accounts add-iam-policy-binding "$NODE_EMAIL" \
  --member="user:${LEARNER_EMAIL}" --role='roles/iam.serviceAccountUser' --project="$PROJECT_ID"
```

## 3. Create an Autopilot cluster and connect

Give the nodes internal IP addresses and use the IAM-authenticated DNS endpoint for the control plane. Cluster creation can take several minutes. If a recent IAM grant hasn’t taken effect, wait briefly and check the cluster status before retrying. [Configure GKE network isolation](https://docs.cloud.google.com/kubernetes-engine/docs/how-to/latest/network-isolation)

```bash
gcloud container clusters create-auto "$CLUSTER" --region="$REGION" \
  --network="$NETWORK" --subnetwork="$SUBNET" --service-account="$NODE_EMAIL" \
  --enable-private-nodes --enable-dns-access --no-enable-ip-access --project="$PROJECT_ID"
```

Write the connection details to the ignored `.local/` directory. Use that file explicitly so each `kubectl` command targets the lab cluster.

```bash
mkdir -p .local
KUBECONFIG="$KUBE_CONFIG" gcloud container clusters get-credentials "$CLUSTER" \
  --region="$REGION" --dns-endpoint --project="$PROJECT_ID"
kubectl --kubeconfig="$KUBE_CONFIG" config current-context
```

Confirm the context includes the lab project, region, and cluster name before applying the manifest.

## 4. Deploy and reach the app

Open [hello-app.yaml](hello-app.yaml) and find the Deployment’s replica count, Pod label, readiness probe, and Service selector. The Service routes port `80` to the container’s named `http` port, which listens on `8080`.

```bash
kubectl --kubeconfig="$KUBE_CONFIG" apply -f hello-app.yaml
kubectl --kubeconfig="$KUBE_CONFIG" rollout status deployment/hello-app --timeout=10m
kubectl --kubeconfig="$KUBE_CONFIG" get deployment,pods,service -l app=hello-app
```

The first Pod can take a few minutes to start while Autopilot provisions capacity. If the rollout times out, inspect scheduling or image-pull events with `kubectl --kubeconfig="$KUBE_CONFIG" describe pods -l app=hello-app`. When ready, expect one available Deployment replica, a ready Pod, and a `ClusterIP` Service. There is no external workload IP or load balancer.

Start a temporary forward bound to Cloud Shell’s loopback address. Keep it running in the first tab while you test the app. [kubectl port-forward](https://kubernetes.io/docs/reference/kubectl/generated/kubectl_port-forward/)

```bash
kubectl --kubeconfig="$KUBE_CONFIG" port-forward --address=127.0.0.1 service/hello-app 8080:80
```

In a second terminal tab in the same Cloud Shell session, run the request below. Expect HTTP `200` and a greeting from the sample app. Stop the forward with **Ctrl+C** in the first tab. If the local port is already taken, choose another local port in both commands.

```bash
curl --fail --silent --show-error --include --max-time 30 http://127.0.0.1:8080/
```

## 5. Clean up

In the first tab, confirm the variables still point to the lab. Delete the cluster to remove its workloads and nodes. Wait for the cluster deletion to finish before removing the node identity or network. If setup stopped partway through, clean up the resources that were created.

```bash
gcloud container clusters delete "$CLUSTER" --region="$REGION" --project="$PROJECT_ID"
```

```bash
gcloud projects remove-iam-policy-binding "$PROJECT_ID" --member="serviceAccount:${NODE_EMAIL}" \
  --role='roles/container.defaultNodeServiceAccount' --condition=None
gcloud iam service-accounts delete "$NODE_EMAIL" --project="$PROJECT_ID"
gcloud compute networks subnets delete "$SUBNET" --region="$REGION" --project="$PROJECT_ID"
gcloud compute networks delete "$NETWORK" --project="$PROJECT_ID"
rm -- "$KUBE_CONFIG"
```

Verify in the Console that the cluster, node service account, subnet, and VPC are gone. Review project billing. In your notes, explain how the Deployment, Pod labels, and Service selector linked the sample app together. Use placeholders for project IDs, addresses, and resource names. Keep kubeconfig and raw output out of Git.
