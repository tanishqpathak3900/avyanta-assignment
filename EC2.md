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


## Execution record — 20 December 2026

Tanishq launched a Mumbai EC2 instance (Ubuntu 24.04 LTS, x86-64, t3.micro, 8 GiB gp3), with SSH restricted to his public IPv4 address. He confirmed the AWS Free plan and MFA. He connected from his Omarchy terminal using the EC2 key pair, kept the private key outside this repository, and cloned this public repository over HTTPS.

The terminal reported Ubuntu 24.04.5 LTS, Git 2.43.0 and Python 3.12.3. The data audit, stock script and all seven tests ran successfully on the server. The following results were observed:

```text
Checked 152 codes, 9 suppliers, 20,652 lines, 3,449 invoices and 218 stock rows.
90 calendar days / 77 open. No unmatched codes or duplicate keys.
151 products | 35 within 7 days (5 out) | 62 over 18 days: INR 682,127.65
3 with no sales: INR 126,200.00 separately.
S03 draft: 261 packs, INR 16,858.36. Hold I111 for recount.
Ran 7 tests in 0.252s
OK
All results verified
```

The final verification was `git diff --exit-code -- results/ && echo "All results verified"`. No differences were reported in the tracked output files. This is evidence of the cloud execution; the server's addressing and key material are intentionally not included here. The instance should remain available for Archit's live review and be terminated together afterward.
