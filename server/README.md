# Server setup (rebuild guide)

These are the files that run on the EC2 server. The server itself is created by Terraform (see the terraform folder). It has no public SSH; we connect with Systems Manager Session Manager.

Status: written from the files on the live server. It has not been re-tested on a fresh machine.

## Files in this folder
| File | Goes to | Purpose |
|---|---|---|
| guardrail-app.service | /etc/systemd/system/ | Runs the sample app as user guardrail, restarts it if it dies |
| health_probe.sh | /opt/guardrail/ (mode 755) | Reports app_health (1 or 0) to CloudWatch |
| guardrail-health-probe.service | /etc/systemd/system/ | Runs the probe once, as user guardrail |
| guardrail-health-probe.timer | /etc/systemd/system/ | Runs the probe every 30 seconds |
| cloudwatch-agent.json | given to the CloudWatch Agent | Memory, disk and app process count metrics |

The app itself is application/app.py in this repo; it goes to /opt/guardrail/app.py.

## Steps (Session Manager terminal on the server)
1. Create the service user and folder:

        sudo useradd --system --shell /sbin/nologin guardrail
        sudo mkdir -p /opt/guardrail

2. Put application/app.py in /opt/guardrail/app.py and health_probe.sh in /opt/guardrail/ (paste with a heredoc, as no inbound access exists). Then: sudo chmod 755 /opt/guardrail/health_probe.sh
3. Put the three unit files in /etc/systemd/system/.
4. Start the app and the probe:

        sudo systemctl daemon-reload
        sudo systemctl enable --now guardrail-app
        sudo systemctl enable --now guardrail-health-probe.timer

5. Install the CloudWatch Agent and give it cloudwatch-agent.json (on Amazon Linux 2023):

        sudo dnf install -y amazon-cloudwatch-agent
        sudo /opt/aws/amazon-cloudwatch-agent/bin/amazon-cloudwatch-agent-ctl -a fetch-config -m ec2 -c file:/path/to/cloudwatch-agent.json -s

## Check it works
- systemctl is-active guardrail-app prints active
- curl -s http://127.0.0.1:8080/health prints {"status": "ok"}
- After 2 to 3 minutes, CloudWatch has GuardRail metrics: mem_used_percent, used_percent, pid_count and app_health.

## Safety notes
- The test-only /leak and /hang addresses are off unless APP_ENABLE_LEAK=1 is set. Never set it in the main service file; use a temporary drop-in and remove it after the test.
- The instance role needs the CloudWatch Agent permission (it also lets the probe publish app_health).
