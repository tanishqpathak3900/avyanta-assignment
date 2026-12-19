# Reproduce the stock review on EC2

Use an AWS Free plan account with MFA. Select Asia Pacific (Mumbai), Ubuntu Server 24.04 LTS and one of the smallest instance types shown as Free Tier eligible for that account. Check storage eligibility in the launch summary. If the console requires the Paid plan, stop and check with Archit.

Create a key pair and save the private key in Omarchy outside this repository. Use a security group with a single inbound rule for SSH on TCP 22 from the laptop’s current public IP only (My IP). Match the host fingerprint to the EC2 system log when connecting for the first time.

On Omarchy, use the SSH client command shown in EC2 under **Connect**. Use the Ubuntu login name `ubuntu` and the private key file you saved. If required, restrict that file to its owner with `chmod 400`. At the Ubuntu prompt, run:

```sh
sudo apt-get update
sudo apt-get install -y git python3
git clone https://github.com/tanishqpathak3900/avyanta-assignment.git
cd avyanta-assignment
python3 audit.py
python3 stock.py
python3 -m unittest -v
git diff --exit-code -- results/
```

On later visits, use `cd ~/avyanta-assignment` and `git pull --ff-only` before rerunning the checks. For the review, try `python3 stock.py --item I026` to trace how 312 routine sales and 19 packs on hand produce a draft purchase of 33 packs.

Keep the instance available for the live review, monitor the Free plan balance and terminate it with Archit afterwards. The private key stays on the laptop.

[AWS Free Tier eligibility](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/ec2-free-tier-usage.html) · [Connecting from Linux](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/connect-linux-inst-ssh.html)
