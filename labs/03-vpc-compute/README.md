# Lab 03 — Build a VPC and inspect a Compute Engine VM

**Time** 35–45 minutes

**Goal** Create a custom VPC, a regional subnet, and a zonal VM with an internal IP address. Inspect the firewall rules that apply to the VM and delete the lab resources.

A VPC network spans regions. Each subnet belongs to one region and supplies internal IP addresses to resources in that region. A Compute Engine VM runs in a zone within the subnet’s region. Firewall rules control which traffic can reach or leave a VM. [VPC networks](https://docs.cloud.google.com/vpc/docs/vpc) · [Regions and zones](https://docs.cloud.google.com/compute/docs/regions-zones)

## Before you begin

- Complete [Lab 01](../01-cloud-shell/README.md). Run the commands one block at a time in the same Bash session in Cloud Shell.
- Use a dedicated, billing-enabled learning project where you can enable the Compute Engine API and create, inspect, and delete networking and Compute Engine resources. If you lack access, use a guided lab with its own project and instructions. [Google Cloud infrastructure training](https://cloud.google.com/learn/training/cloud-infrastructure)
- Review the [billing and cleanup guidance](../../docs/roadmap.md#before-provisioning-resources). This lab creates one `e2-micro` VM and a 10 GB standard persistent disk. Rates and Free Tier eligibility depend on your usage and location. Delete both after the lab. [VM pricing](https://cloud.google.com/products/compute/pricing) · [Compute Engine disks and images pricing](https://cloud.google.com/compute/disks-image-pricing)

## 1. Confirm your project and location

Replace `YOUR_LEARNING_PROJECT_ID`. If you change the region or zone, choose a zone in that region that supports `e2-micro`. Confirm the account and project shown belong to your lab before enabling the API. Run the setup block once so the generated names stay consistent across the lab.

```bash
PROJECT_ID='YOUR_LEARNING_PROJECT_ID'
REGION='us-central1'
ZONE='us-central1-a'
SUBNET_CIDR='10.30.0.0/24'
LAB_SUFFIX="$(date +%s)-${RANDOM}"
VPC="lab03-vpc-${LAB_SUFFIX}"
SUBNET="lab03-subnet-${LAB_SUFFIX}"
VM="lab03-vm-${LAB_SUFFIX}"
VM_TAG="lab03-icmp-${LAB_SUFFIX}"
FIREWALL_RULE="lab03-allow-icmp-${LAB_SUFFIX}"

gcloud auth list --filter=status:ACTIVE --format='value(account)'
gcloud projects describe "$PROJECT_ID" --format='value(projectId)'
```

## 2. Create the VPC and subnet

Custom subnet mode lets you choose where the VPC has subnets and what address ranges they use. Here you create one subnet in the VM’s region. If any create command fails, resolve the error before proceeding. [Create and manage VPC networks](https://docs.cloud.google.com/vpc/docs/create-modify-vpc-networks)

```bash
gcloud services enable compute.googleapis.com --project="$PROJECT_ID"

gcloud compute networks create "$VPC" --subnet-mode=custom \
  --project="$PROJECT_ID"

gcloud compute networks subnets create "$SUBNET" --network="$VPC" \
  --region="$REGION" --range="$SUBNET_CIDR" --project="$PROJECT_ID"
```

## 3. Create and inspect a VM

The VM uses a public Debian 12 image and has no external IP or attached service account. You can inspect it from Cloud Shell using the Compute Engine API. This lab uses the VM for inspection only. [VM creation flags](https://docs.cloud.google.com/sdk/gcloud/reference/compute/instances/create)

```bash
gcloud compute instances create "$VM" \
  --project="$PROJECT_ID" --zone="$ZONE" --machine-type=e2-micro \
  --subnet="$SUBNET" --no-address --no-service-account --tags="$VM_TAG" \
  --image-family=debian-12 --image-project=debian-cloud \
  --boot-disk-type=pd-standard --boot-disk-size=10GB

gcloud compute instances describe "$VM" --project="$PROJECT_ID" --zone="$ZONE" \
  --format='yaml(status,networkInterfaces,disks)'
```

Confirm the status is `RUNNING`, `networkInterfaces` shows the new subnet, and `networkIP` is in `10.30.0.0/24`. Confirm there is no external `natIP`. Under `disks`, note the boot disk name and check that `autoDelete` is `true`.

## 4. Add and inspect an ingress rule

Create a rule that allows ICMP, the protocol used by `ping`, from the lab subnet to VMs with the lab tag. This VPC has an implied deny for ingress unless traffic matches an applicable allow rule. The rule you create is scoped by both its source range and target tag. [VPC firewall rules](https://docs.cloud.google.com/firewall/docs/firewalls)

```bash
gcloud compute firewall-rules create "$FIREWALL_RULE" --network="$VPC" \
  --direction=INGRESS --action=ALLOW --rules=icmp \
  --source-ranges="$SUBNET_CIDR" --target-tags="$VM_TAG" --project="$PROJECT_ID"

gcloud compute instances network-interfaces get-effective-firewalls "$VM" \
  --network-interface=nic0 --zone="$ZONE" --project="$PROJECT_ID"
```

Find the lab rule in the output. Check that its direction is ingress, its allowed protocol is ICMP, and its source and target match the lab values. Effective firewall output can also include policies inherited from a folder or organization. [Inspect effective firewall rules](https://docs.cloud.google.com/sdk/gcloud/reference/compute/instances/network-interfaces/get-effective-firewalls)

## 5. Clean up

Keep the same shell variables and confirm they refer to this lab’s resources. Delete the VM and boot disk first, then the firewall rule, subnet, and VPC. If setup failed partway through, delete the resources that were created.

```bash
gcloud compute instances delete "$VM" --zone="$ZONE" --project="$PROJECT_ID" \
  --delete-disks=boot

gcloud compute firewall-rules delete "$FIREWALL_RULE" --project="$PROJECT_ID"

gcloud compute networks subnets delete "$SUBNET" \
  --region="$REGION" --project="$PROJECT_ID"

gcloud compute networks delete "$VPC" --project="$PROJECT_ID"
```

Confirm the VM and its boot disk are gone in **Compute Engine**, and the VPC, subnet, and rule are gone in **VPC network** and **Firewall**. If a lab-created disk remains, delete it by its exact name and zone. The Compute Engine API can stay enabled for later labs.

In your notes, explain why the VM’s zone had to belong to the same region as the subnet, and which two fields restricted the ICMP rule. Use placeholders for your account, project ID, resource names, and IP addresses.

## Next lab

Continue to [Lab 04 — Store an object and query public data](../04-storage-bigquery/README.md).
