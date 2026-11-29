# AWS concepts, as this project meets them

A study companion rather than a reference. Each entry covers an AWS concept at the point
where this project uses it, and says why it matters here. It grows with the work: **a PR
that introduces a concept adds its entry in that same PR.**

Each entry has four lines:

- **What:** the concept, in plain terms.
- **Here:** how this project uses it, and which step of the phase plan introduces it.
- **Say it:** one sentence worth being able to say in an interview.
- **See it:** a read-only command to look at the real thing. Run these; seeing the actual
  resource is what makes the concept stick.

The "See it" commands assume you are signed in with `aws sso login`. Where a command needs
the account ID, it fetches it with `aws sts get-caller-identity`.

**Index:** [Regions](#regions) · [Account ID and ARNs](#account-id-and-arns) ·
[Default VPC](#default-vpc) · [Root user](#root-user) · [IAM users](#iam-users) ·
[IAM Identity Center](#iam-identity-center) · [Organizations](#organizations) ·
[Trusted access](#trusted-access) · [Service-linked roles](#service-linked-roles) ·
[Organizational Unit (OU)](#organizational-unit-ou) ·
[Service Control Policy (SCP)](#service-control-policy-scp) ·
[OrganizationAccountAccessRole](#organizationaccountaccessrole) · [Budgets](#budgets) ·
[Cost Anomaly Detection](#cost-anomaly-detection) ·
[CloudFormation and CDK](#cloudformation-and-cdk) ·
[Change sets, stack events and logical IDs](#change-sets-stack-events-and-logical-ids) ·
[Apps, stacks and constructs](#apps-stacks-and-constructs) ·
[L1 and L2 constructs](#l1-and-l2-constructs) · [Custom resources](#custom-resources) ·
[Deletion policy and termination protection](#deletion-policy-and-termination-protection) ·
[Resource import and drift](#resource-import-and-drift) ·
[Cross-stack references](#cross-stack-references) ·
[Environments](#environments) · [CDK bootstrap](#cdk-bootstrap) ·
[Tags and cost allocation tags](#tags-and-cost-allocation-tags) ·
[Route 53 hosted zones and delegation](#route-53-hosted-zones-and-delegation) ·
[ACM certificates and DNS validation](#acm-certificates-and-dns-validation) ·
[CloudFront distributions, behaviours and caching](#cloudfront-distributions-behaviours-and-caching) ·
[Cache policies and the cache key](#cache-policies-and-the-cache-key) ·
[Origin Access Control (OAC)](#origin-access-control-oac) ·
[Response headers policies](#response-headers-policies) ·
[CloudFront Functions](#cloudfront-functions) ·
[Route 53 alias records](#route-53-alias-records) ·
[SES identities, the sandbox and DKIM](#ses-identities-the-sandbox-and-dkim) ·
[EventBridge Scheduler and universal targets](#eventbridge-scheduler-and-universal-targets) ·
[CloudTrail](#cloudtrail) ·
[S3 buckets, bucket policies and lifecycle rules](#s3-buckets-bucket-policies-and-lifecycle-rules) ·
[Config](#config) · [GuardDuty](#guardduty) ·
[EventBridge rules and SNS topics](#eventbridge-rules-and-sns-topics) ·
[IAM OIDC federation](#iam-oidc-federation) ·
[CloudFront standard logs and vended log delivery](#cloudfront-standard-logs-and-vended-log-delivery)

---

## Phase A — Ground the domain

### Foundations

#### Regions

**What:** AWS runs as separate regions, each a cluster of data centres, such as `eu-west-2`
(London). Most resources live in one region. A few services are **global**, among them IAM,
Organizations, CloudFront and Route 53.

**Here:** almost everything runs in `eu-west-2`. **`us-east-1` is the exception**, and the
reason the workload account was bootstrapped there too in step 5, and the management account
in step 4c. CloudFront only accepts certificates issued there, so step 7's certificate stack,
`HarpguruCertificate`, lives there. Since step 4b, `HarpguruConfigEdge` does, because Config
records Route 53 zones and CloudFront distributions only in `us-east-1`; and since step 4c, a
GuardDuty stack in each account, because a detector only watches its own region. Some billing
APIs also answer only there. The org trail lives in London but records every region, refused
calls included.

**Say it:** "Most of the stack is in London, but the CloudFront certificate has to be in
`us-east-1`, because CloudFront is a global service anchored there."

**See it:** `aws configure get region`

#### Account ID and ARNs

**What:** the 12-digit account ID identifies an AWS account. An **ARN** (Amazon Resource
Name) identifies any single thing in AWS, and the account ID sits inside it. For example,
`arn:aws:sts::<account>:assumed-role/<role>/<session>`.

**Here:** the account ID is not a secret, because knowing it grants nothing. It is still
kept out of this public repo. The CDK app reads the management account's from your login at
deploy time, and the workload account's from the gitignored `deploy.local.json`.

**Say it:** "An account ID identifies; it doesn't authorise. Access always needs
credentials."

**See it:** `aws sts get-caller-identity`. The `Arn` it prints shows you as an assumed role
rather than a user.

#### Default VPC

**What:** a VPC (Virtual Private Cloud) is a private network inside one region. AWS creates a
**default VPC** in every region of every new account, with a public subnet in each
availability zone and an internet gateway, so that an EC2 instance launched without any
networking choices can still reach the internet. It costs nothing while nothing runs in it.

**Here:** nothing uses one. Each account has one in every region, 17 each. They are left as
AWS made them, neither imported nor deleted, because they are AWS defaults rather than manual
work; the reasoning is in `docs/outside-cdk.md`. In the workload account, 15 of them can't be
touched at all: the region lock denies every action outside the two allowed regions, deletion
included. Phase F's VPC is to be designed from scratch, without NAT gateways.
*(PR `1-identity-import`)*

**Say it:** "Every account starts with a default VPC in every region. It's free, but it's a
public network nobody designed. Many hardened accounts delete it; I left mine, because
nothing runs there and the SCPs bound what could."

**See it:**
`aws ec2 describe-vpcs --profile harpguru --filters Name=is-default,Values=true --query 'Vpcs[].CidrBlock'`
shows `172.31.0.0/16`, the range every default VPC uses. Add `--region us-east-1` for the other.

### Identity: who you are when you call AWS

#### Root user

**What:** the identity created with the account, which signs in with the account's email
address. It can do everything, including a few things nothing else can, such as closing the
account. It can't be restricted by IAM.

**Here:** used only for setup checks, and protected by MFA. Day-to-day access goes through
Identity Center instead. An account created through Organizations, like `harpguru`, starts
with a root user that has no password, although one can be set through "forgot password"
on its email address. So the `harpguru-deny-root` SCP denies the root user every action in
the workload account, live since step 3's deploy on 2026-10-22. AWS's newer **centralised root access** goes
further. It takes three settings in the management account: trusted access for IAM in
Organizations, then **root credentials management**, which lets the management account
delete member accounts' root credentials, and **privileged root actions**, which lets it do
the few tasks that need root without anyone signing in as root. With it on, new member accounts
are created with no root credentials and can't recover them. It is deferred to a step of its
own, a decision in the Phase A plan; switched on after `harpguru` exists, it can
still delete that account's credentials. *(PR `1-org-accounts`)*

**Say it:** "Root has MFA and isn't used day to day; member accounts have their root user
blocked by an SCP."

**See it:** `aws iam get-account-summary --query 'SummaryMap.AccountMFAEnabled'`. `1` means
root MFA is on.

#### IAM users

**What:** long-lived identities inside one account, each with a password and, optionally,
access keys. They sign in on the three-field page: account ID, username, password.

**Here:** **there are none, deliberately.** Long-lived access keys are the classic way
credentials leak. That's also why `jslog` fails on the three-field page: `jslog` is not an
IAM user.

**Say it:** "No IAM users and no access keys. Humans come in through Identity Center, and CI
comes in through OIDC federation."

**See it:** `aws iam list-users`, which returns an empty list.

#### IAM Identity Center

**What:** single sign-on for AWS, formerly called "AWS SSO". It holds users centrally,
separate from any one account. A **permission set** such as `AdministratorAccess` is turned
into an **IAM role** in each account it's assigned to. Signing in gives you temporary
credentials for that role.

**Here:** an **organization instance** in `eu-west-2`. You sign in at the access portal, and
`aws sso login --use-device-code` gets the CLI's short-lived credentials. The
`AdministratorAccess` permission set and its assignment to the management account were made
in the console, and on 2026-10-22 were imported into `HarpguruIdentity`, so they are code too
now (see [Resource import and drift](#resource-import-and-drift)). Its assignment to the
workload account was code from the start: an
`AWS::SSO::Assignment` in `HarpguruAccounts`, which also creates the
`AWSReservedSSO_AdministratorAccess_*` role in the new account. Since step 3's deploy on
2026-10-22, one login covers two accounts: the CLI reaches the new one through a second
profile, `harpguru`, which reuses the same SSO session. *(PRs `1-org-accounts`,
`1-identity-import`)*

**Say it:** "People never have credentials in an account. They sign in once and assume a
role, and the credentials expire in hours."

**See it:**
`aws iam list-roles --query "Roles[?starts_with(RoleName,'AWSReservedSSO')].RoleName"`
lists the role your permission set became; add `--profile harpguru` to see it in the workload
account. `aws sts get-caller-identity --profile harpguru` shows you signed in there as that role.

**How long things last.** There are two lifetimes. The role credentials last as long as the
permission set's session duration, which for `AdministratorAccess` is one hour; the CLI
renews them silently while you are signed in. Being signed in is the second lifetime: the
token `aws sso login` caches, which lasts for Identity Center's session duration (AWS's
default is 8 hours; this instance's setting hasn't been checked). When it runs out, every
command fails with "Token has expired and refresh failed", and the fix is to sign in again.
`jq -r 'select(.startUrl) | .expiresAt' ~/.aws/sso/cache/*.json` shows when the token
expires, and works even when signed out. Print only that field: the same files hold the token
itself.
`aws sso-admin describe-permission-set --instance-arn <arn> --permission-set-arn <arn> --query PermissionSet.SessionDuration`
shows the role lifetime, as an ISO 8601 duration such as `PT1H`.

### Accounts and guardrails

#### Organizations

**What:** groups AWS accounts under one **management account**, which pays everyone's bill
(consolidated billing) and sets the rules for the member accounts. An account is AWS's
strongest isolation boundary: resources in different accounts can't touch each other
unless they are deliberately allowed to.

**Here:** the organisation already exists, and your original account is its management
account. Step 3 added a `harpguru` workload account in the `HarpguruAccounts` stack, deployed
on 2026-10-22, when creating it took under a minute. The
management account keeps only billing, identity and audit, and runs no workloads.
**Creating an account is the hard-to-undo step:** closing one takes a 90-day post-closure
period, during which it still counts against the Organization's account quota (10 by default).
Its name and email can't be changed through CloudFormation afterwards: AWS's resource docs say
such an update fails, and so does its rollback. The same docs say only the root user can change
them, which is out of date. They can still be changed outside the stack:
the management account can rename a member account and start an email change with the
Account Management API (`aws account put-account-name` and `start-primary-email-update`),
once that API's trusted access is switched on. The stack's template then no longer matches the
account, so the plan is to get both right first time. *(PR `1-org-accounts`)*

**Say it:** "Workloads go in member accounts. That limits how much damage one mistake can do,
and it's the only way SCPs can apply to them."

**See it:** `aws organizations list-accounts --query 'Accounts[].[Name,Status]'`

#### Trusted access

**What:** an Organization-wide switch that lets a named AWS service act across every account,
for example CloudTrail writing one trail for all of them. AWS's guides say switching it on
creates the service's **service-linked role**; for CloudTrail it didn't, see below. The console flips it for you when you set a
service up there; the API, and so CloudFormation, expects it to be on already.

**Here:** `sso.amazonaws.com` was switched on by Identity Center. Step 4a switches on
`cloudtrail.amazonaws.com` with one CLI command before the trail's deploy. There is no
resource type for it, so it is logged in `docs/outside-cdk.md`. CloudTrail's service-linked
role didn't come with the switch, as the guide said it would; it arrived with the trail.
*(PR `1-org-trail`)*

**Say it:** "Org-wide features need trusted access first; the console hides that step, and
infrastructure as code makes you take it yourself."

**See it:** `aws organizations list-aws-service-access-for-organization --query 'EnabledServicePrincipals[].ServicePrincipal'`

#### Service-linked roles

**What:** an IAM role that belongs to an AWS service, under the path `/aws-service-role/`.
The service defines what it may do, and only the service can change it. You can create or
delete one, but not edit it. SCPs don't apply to them.

**Here:** most arrived on their own: Organizations', Identity Center's and CloudTrail's, the
last in both accounts, made by the org trail; and in both accounts GuardDuty's two,
`AWSServiceRoleForAmazonGuardDuty` and `AWSServiceRoleForAmazonGuardDutyMalwareProtection`, made
with the first detector on 2026-11-05. `HarpguruConfig` creates Config's,
`AWSServiceRoleForConfig`, and both regions' recorders use it. It can read resources but not
write to S3, so Config delivers as the `config.amazonaws.com` service principal, which the
bucket policy lets in. *(PRs `1-config`, `1-guardduty`)*

**Say it:** "A service-linked role is the service's own identity in your account, with
permissions AWS maintains, so nobody has to write or update that policy."

**See it:** `aws iam list-roles --path-prefix /aws-service-role/ --profile harpguru --query 'Roles[].RoleName'`

#### Organizational Unit (OU)

**What:** a folder for accounts inside an organisation. OUs can be nested, and policies
attached to an OU apply to every account in it.

**Here:** step 3 created a `Workloads` OU, which holds the `harpguru` account. The rules live on
the OU, so a future lab or staging account inherits them just by being placed there. The OU
and its SCPs are deployed in `HarpguruGuardrails` **before** the account stack, so the
account was created inside a governed OU, with no gap. *(PR `1-org-accounts`)*

**Say it:** "Policies attach to OUs, not to individual accounts, so a new account is
governed from the moment it's filed."

**See it:**
`aws organizations list-organizational-units-for-parent --parent-id $(aws organizations list-roots --query 'Roots[0].Id' --output text)`

#### Service Control Policy (SCP)

**What:** a limit on what any identity in an account or OU can do. **It grants nothing; it
only limits.** Even `AdministratorAccess` can't exceed it. SCPs never apply to the
management account.

**Here:** SCPs aren't switched on until something calls `EnablePolicyType` on the root: no
CloudFormation resource does it, so `HarpguruPolicyTypes` does it through a custom resource.
Switching them on also attaches AWS's `FullAWSAccess` policy
everywhere, because every target needs at least one SCP; the deny policies then cut
holes in it. `HarpguruGuardrails` attaches five to `Workloads`, each a separate policy so
each is readable on its own (the limit is 10 per target, checked against AWS's quotas page on
2026-10-14 and again on 2026-11-03; it was once 5):
- `harpguru-region-lock` denies actions outside `eu-west-2` and `us-east-1`, exempting the five
  global services in the IAM guide's example (CloudFront, IAM, Organizations, Route 53 and
  Support). The Organizations guide's version exempts far more. Most global services are
  served from `us-east-1`, which is allowed anyway, so the list is a safety margin.
  `us-east-1` is allowed at all mainly because CloudFront only accepts ACM certificates issued
  there (see [Regions](#regions)); without it, step 7 could not create the certificate
- `harpguru-deny-root` denies the root user
- `harpguru-deny-leave-org` denies leaving the organisation
- `harpguru-protect-config` denies stopping, deleting or changing Config's recorder and
  delivery channel, **except to CloudFormation acting as CDK's `cdk-hnb659fds-cfn-exec-role-*`**,
  so a deploy can still change it. That's a condition on `aws:PrincipalArn`, the role making
  the call. It guards against accidents and credentials used outside CDK, not against the
  owner. The trail needs no such policy: it lives in the management account, where SCPs never
  apply, and member accounts can't change an org trail anyway
- `harpguru-protect-guardduty` does the same for GuardDuty: it denies deleting or suspending a
  detector, the filters and trusted IP lists that would silence it, and changing the rule and
  topic that email its findings, and setting a filter policy on the subscription
  (`sns:SetSubscriptionAttributes`, since step 4d), again except to CDK's deploys. It leaves
  two gaps, which step 4c of the plan lists: the unsubscribe link in each email, which needs
  no credentials, and archiving a finding by hand

How SCPs are switched on is in [Custom resources](#custom-resources).
*(PRs `1-org-accounts`, `1-scp-custom-resource`, `1-config`, `1-guardduty`, `1-guardduty-sns-gap`)*

**Say it:** "An action is only allowed if IAM allows it and no SCP denies it. An explicit deny
anywhere wins."

**See it:** `aws organizations list-roots --query 'Roots[0].PolicyTypes'` is empty until SCPs
are switched on, which they have been since 2026-10-22.
`aws organizations list-policies --filter SERVICE_CONTROL_POLICY --query 'Policies[].Name'`
lists the six SCPs, `FullAWSAccess` included, and
`aws organizations describe-policy --policy-id <id> --query Policy.Content --output text | jq`
shows one policy exactly as written in `lib/guardrails-stack.ts`.
To watch the region lock refuse a call from inside the workload account:
`aws sqs list-queues --region us-west-2 --profile harpguru` fails with "explicit deny in a
service control policy", and the same call in `eu-west-2` succeeds.

#### OrganizationAccountAccessRole

**What:** an IAM role that Organizations creates in every account it creates. It has
administrator rights in that account and **trusts the management account**, so principals
there can assume it. Assuming a role in another account is the general cross-account
pattern: the role's **trust policy** says who may assume it, and its permissions say what
they can do once they have.

**Here:** `harpguru` gets one automatically. It's the way back in if the Identity Center
assignment ever breaks, so it's left in place. Day-to-day access still goes through Identity
Center, and SCPs still limit this role like any other identity in the account.
*(PR `1-org-accounts`)*

**Say it:** "Cross-account access is a role with a trust policy, never a shared credential.
Organizations makes one in each new account as a break-glass route from the management
account."

**See it:** using the workload account's profile,
`aws iam get-role --role-name OrganizationAccountAccessRole --profile harpguru --query 'Role.AssumeRolePolicyDocument'`
shows the trust policy naming the management account.

### Cost

#### Budgets

**What:** a spending threshold with email alerts on actual or forecast spend. **A budget does
not stop spending.** It only tells you. Billing data refreshes a few times a day, so alerts
lag behind the spending itself.

**Here:** `harpguru-monthly` is a $10 budget as code in the `HarpguruBudget` stack, deployed
on 2026-10-13 as this project's first deploy, alerting at 50, 80
and 100% of actual spend and at 100% of forecast. It sits in the management account, which
pays every member account's bill, so it covers the whole Organization. It ignores credits and
refunds, so a promotional credit can't hide real usage. It replaced a console-made
`My Zero-Spend Budget`, which was deleted once it was live, because from step 6 the hosted
zone's $0.50 a month would set it off every month. The rule is:
**budget before the first deploy.** *(PR `1-budget`)*

**Say it:** "Budgets alert rather than cap, so the alarm goes in before anything that can
spend."

**See it:**
`aws budgets describe-budgets --account-id $(aws sts get-caller-identity --query Account --output text) --query 'Budgets[].[BudgetName,BudgetLimit.Amount]'`

#### Cost Anomaly Detection

**What:** a free service that learns your normal spending pattern and emails you when spend
jumps outside it, even if you're still below any budget.

**Here:** its default monitor is already running, with a daily email, so nothing is built
for it. It was made in the console, and is deliberately left out of CDK: see
`docs/outside-cdk.md`.

**Say it:** "Budgets catch totals; anomaly detection catches a sudden jump in rate, like a
runaway resource on day two."

**See it:** `aws ce get-anomaly-monitors --region us-east-1 --query 'AnomalyMonitors[].MonitorName'`

### Infrastructure as code

#### CloudFormation and CDK

**What:** **CloudFormation** creates and updates AWS resources from a template. It groups
them into **stacks** and keeps track of what each stack contains on AWS's side, rolling back
if an update fails. **CDK** lets you write that template in TypeScript. `cdk synth` produces
the CloudFormation template, `cdk diff` shows what would change, and `cdk deploy` applies it.

**Here:** all infrastructure is CDK, starting in step 1. Terraform is kept for deliberate,
throwaway labs only. CloudFormation keeps its record on AWS rather than in the container, so
destroying the container can never lose track of what's deployed. You run `cdk diff` and
`cdk deploy` yourself, and reading the diff is part of the learning.

**Say it:** "CDK compiles to CloudFormation, so the record of what's deployed lives in AWS
rather than on my laptop, and CloudFormation is what the exam tests."

**See it:** `aws cloudformation list-stacks --stack-status-filter CREATE_COMPLETE UPDATE_COMPLETE --query 'StackSummaries[].StackName'`

#### Change sets, stack events and logical IDs

**What:** what happens inside a deploy.
- A **change set** is CloudFormation's list of proposed changes to a stack. It's worked out
  first and then run, and it disappears once it has been run.
- Each step of the deploy is recorded as a **stack event**. When a deploy fails, the earliest
  `FAILED` event gives the reason, and the `ROLLBACK` events after it are CloudFormation undoing
  the rest. The console lists events newest first, so there it is the lowest `FAILED` line.
- Each resource has a **logical ID**, its name in the template, and a **physical ID**, the
  real thing's name in AWS. CloudFormation tracks resources by logical ID.

**Here:** `cdk diff` builds a read-only change set; `cdk deploy` builds one and runs it. The
first deploy, `HarpguruBudget` on 2026-10-13, took 13 seconds from `REVIEW_IN_PROGRESS` to
`CREATE_COMPLETE`. The budget's logical ID is `Monthly`, taken from
`new CfnBudget(this, 'Monthly', …)`, and its physical ID is `harpguru-monthly`. Renaming
`'Monthly'` in the code would make the next deploy delete the budget and create a new one.
*(PR `1-budget`)*

A new stack exists from the moment its first change set is made, in `REVIEW_IN_PROGRESS`.
On 2026-10-22 the first `cdk deploy HarpguruPolicyTypes`, run with `!` and so without a
terminal to ask for approval of IAM changes, made its change set and then gave up. It left
an empty `REVIEW_IN_PROGRESS` stack with termination protection already on, so it couldn't
tidy that stack up. The fix was to switch protection off, delete the empty stack, and
deploy again with `--require-approval never` once the diff had been read. That flag skips
the approval prompt, which is the step that shows the IAM and other security changes before
anything runs, so the diff read beforehand becomes the only review.

**Say it:** "CloudFormation tracks resources by logical ID, so renaming a construct means
replacing the resource; I read the diff for replacements before every deploy."

**See it:** read the events oldest first, and match logical IDs to physical ones:
`aws cloudformation describe-stack-events --stack-name HarpguruBudget --query 'reverse(StackEvents)[].[Timestamp,LogicalResourceId,ResourceStatus]' --output table`
and
`aws cloudformation describe-stack-resources --stack-name HarpguruBudget --query 'StackResources[].[LogicalResourceId,PhysicalResourceId,ResourceType]' --output table`.
In the console, the same views are the **Events** and **Resources** tabs of the stack in
CloudFormation, in London.

#### Apps, stacks and constructs

**What:** CDK's three levels.
- A **construct** is any building block, from one S3 bucket to a whole website made of
  many resources.
- A **stack** is a group of constructs deployed together as one CloudFormation stack, into
  one account and one region.
- The **app** is the root, holding every stack.

**Here:** the app is `infra/bin/harpguru.ts`. Each Phase A step adds a stack, starting with
`HarpguruBudget` in step 2. Stacks are split by **lifecycle and location**: the budget, the organisation and the
DNS zone change rarely, and the certificate has to live in `us-east-1`. That keeps any one
deploy small and its diff readable. *(PR `1-cdk-app`)*

**Say it:** "A stack is the unit of deployment, so I split them by what changes together and
where it has to live."

**See it:** `cd infra && cdk ls` lists the stacks. `cdk synth` writes each one's template to
`cdk.out/`, and it's worth opening one to see the CloudFormation that CDK actually produces.

#### L1 and L2 constructs

**What:** CDK constructs come in levels.
- **L1** constructs are named `Cfn*`, such as `CfnBudget`. Each maps one-to-one onto a
  CloudFormation resource and is generated from its schema. You set every property yourself,
  in CloudFormation's own shape.
- **L2** constructs, such as `s3.Bucket`, are hand-written. They add sensible defaults, helper
  methods such as `bucket.grantRead(role)`, and support for tagging.
- **L3** constructs, or patterns, combine several resources into one, such as a whole
  static site.

**Here:** Budgets has no L2, so `HarpguruBudget` uses `CfnBudget`. One consequence: CDK's
`Tags.of()` skips it, so the app-root tags never reach it. The stack sets `resourceTags` by
hand, and a test checks that the tags are there. Step 8 is the first L2-heavy stack.
*(PR `1-budget`)*

**Say it:** "When a service has no L2, I drop to the `Cfn` construct. It's the raw
CloudFormation resource with types, and I lose the defaults and the tagging."

**See it:** `cd infra && cdk synth HarpguruBudget`. The properties in the template have the
same shape as the `CfnBudget` props in `lib/budget-stack.ts`, which is what makes it L1.

#### Custom resources

**What:** a way to make CloudFormation do something it has no resource type for. You supply
code, usually a Lambda function, that CloudFormation calls on create, update and delete. CDK's
`AwsCustomResource` builds one that makes a single AWS API call, with the Lambda and its IAM
role generated for you.

**Here:** `HarpguruPolicyTypes` holds one, which calls `EnablePolicyType` to switch SCPs on for
the root. The danger is the reverse call: `DisablePolicyType` would detach every SCP in the
Organization. So that can never happen, there are three layers. The resource has no delete
call, and no update call either. It is `Retain`, so CloudFormation never even asks it to
delete. And it sits alone in a termination-protected stack, so no change to the guardrails can
reach it. Termination protection adds little to the first two, but it keeps the Lambda in
place, and it makes a deliberate delete take two steps. Its Lambda's role may call
`organizations:EnablePolicyType` and nothing else. It ignores
`PolicyTypeAlreadyEnabledException`, so it does no harm if SCPs were already switched on by
hand. The alternative was a one-off CLI command, which avoids the Lambda
and role in the management account. Deployed on 2026-10-22, the stack holds five resources besides CDK's own metadata:
the custom resource, the Lambda, its role, the role's policy, and a log group for the Lambda.
The diff had not been expected to show the log group. This CDK version creates it explicitly, so
it carries the project's tags and keeps logs for two years, at no real cost for a function
that ran once. *(PRs `1-org-accounts`, `1-scp-custom-resource`)*

Step 8 meets a second kind: CDK's `BucketDeployment`, which uploads the site's files. CDK
first puts them in its own asset bucket, and on each deploy where they changed, a Lambda it
provides copies them into the site's bucket, deletes any that are gone, and invalidates
CloudFront's cache. `HarpguruSite` uses two, because the AASA file needs its content type set
by hand: one for that file alone, one for everything else. *(PR `1-site`)*

**Say it:** "When CloudFormation has no resource for something, a custom resource runs code
for it. If the reverse of that action is dangerous, I give it no delete handler and retain it."

**See it:**
`aws cloudformation describe-stack-resources --stack-name HarpguruPolicyTypes --query 'StackResources[].[LogicalResourceId,ResourceType]' --output table`
shows the custom resource beside its Lambda, role, policy and log group, and
`aws organizations list-roots --query 'Roots[0].PolicyTypes'` shows what it switched on.

#### Deletion policy and termination protection

**What:** two different safety catches.
- A resource's **`DeletionPolicy`** says what happens to the real thing when CloudFormation
  stops managing it. `Delete` removes it; `Retain` leaves it in place and only drops it from
  the stack. **`UpdateReplacePolicy`** does the same for the old copy when an update replaces
  a resource.
- **Termination protection** is a setting on a whole stack that refuses `delete-stack` until
  someone switches it off.

**Here:** the `harpguru` account is `Retain` for both, set with
`applyRemovalPolicy(RemovalPolicy.RETAIN)`, although `Retain` is already CloudFormation's
default for accounts. `HarpguruGuardrails` and `HarpguruAccounts` both have termination
protection, because deleting the first would strip the guardrails off the OU.
`HarpguruPolicyTypes` has it too, and its custom resource is `Retain`. `HarpguruIdentity` has
it as well, and its imported permission set and assignment are both `Retain`, as every
imported resource must have a deletion policy. `HarpguruDns`, in the workload account, has
both: its hosted zone is `Retain`, because once the domain is delegated to it, a replacement
would come with new nameservers. `HarpguruTrail`, `HarpguruConfig` and `HarpguruConfigEdge`
have termination protection, and the trail's and Config's buckets are `Retain`, so the record
outlives a stack. That has a cost: Config's bucket has a fixed name, so when its first deploy
rolled back, the retained, empty bucket held the name the retry needed, and had to be deleted
by hand first. `HarpguruBudget` and `HarpguruMailCanary` have neither.
*(PRs `1-org-accounts`, `1-scp-custom-resource`, `1-identity-import`, `1-dns-zone`,
`1-org-trail`, `1-config`)*

**Say it:** "Retain protects a resource from its stack; termination protection protects the
stack from a careless delete. Anything stateful or irreplaceable gets both."

**See it:**
`aws cloudformation describe-stacks --query 'Stacks[].[StackName,EnableTerminationProtection]' --output table`.
Since 2026-10-22, step 3's three stacks and `HarpguruIdentity` show `True`, and
`HarpguruTrail` since 2026-10-30. Add `--profile harpguru` to see `HarpguruDns` and
`HarpguruConfig`, and `--region us-east-1` as well for `HarpguruConfigEdge`; all show `True`.

#### Resource import and drift

**What:** **resource import** adopts something that already exists into a stack, without
recreating it. You write the resource in the template as it really is, give CloudFormation its
identifiers, and it makes an `IMPORT` change set. **An import doesn't apply the template to
the resource**: a property that differs stays as it is, and becomes drift. The one thing it
does add is CloudFormation's own `aws:cloudformation:*` tags, on resources that take tags.
Every imported resource must carry a deletion policy; both here are `Retain`. **Drift** is any difference between what a
template says and what is really there, and **drift detection** compares them on demand. A
diff can't help here: it compares templates, not reality, and it shows an import as an addition.

**Here:** `HarpguruIdentity` (step 3b) adopts the console-made `AdministratorAccess`
permission set and its management account assignment, with `cdk import` and a resource
mapping printed by `infra/scripts/identity-import-mapping.sh`. The code left off the project
tags the console never set, so the drift check after the import came back `IN_SYNC` on
2026-10-22; the tags went on afterwards in an ordinary deploy. A plain `cdk deploy` would have
failed: the diff's change set was already refused by early validation, because the assignment
"already exists". *(PR `1-identity-import`)*

**Say it:** "Import adopts a resource as it is, and only then do I change it, in a normal
deploy; drift detection, not a diff, is what tells me the template matches reality."

**See it:** the import in the stack's events, as `IMPORT_COMPLETE` lines:
`aws cloudformation describe-stack-events --stack-name HarpguruIdentity --query 'reverse(StackEvents)[].[LogicalResourceId,ResourceStatus,ResourceStatusReason]' --output table`.
Drift detection:
`aws cloudformation detect-stack-drift --stack-name HarpguruIdentity`, then, a few seconds later,
`aws cloudformation describe-stack-resource-drifts --stack-name HarpguruIdentity --query 'StackResourceDrifts[].[LogicalResourceId,StackResourceDriftStatus]'`.

#### Cross-stack references

**What:** how one stack uses a value another stack creates. In CDK you just pass the value,
such as `guardrails.workloadsOu.attrId`, and CDK writes the plumbing. Which plumbing depends on
the `@aws-cdk/core:defaultCrossStackReferences` setting in `infra/cdk.json` (set to `"weak"`
here), and on whether the two
stacks share a region:

| | Same region | Different regions |
| --- | --- | --- |
| **Strong**, the default if the setting is absent | an **Output with an Export**, read with `Fn::ImportValue` | custom resources that copy the value into an SSM parameter in the consumer's region |
| **Weak**, our setting since `1-cdk-app` | a plain **Output**, read with `Fn::GetStackOutput` | a plain **Output**, read with `Fn::GetStackOutput`, which names the producer's region |

A strong reference locks the producer: CloudFormation refuses to change or delete an export
while another stack imports it. A weak one locks nothing; the consumer reads the output when
it deploys and keeps that value until its next deploy. Weak is what `cdk init` writes for new
projects.

**Here:** `HarpguruAccounts` reads the `Workloads` OU's ID from `HarpguruGuardrails`'s output.
The reference also makes CDK deploy the guardrails first, which is the order we want. Being
weak, it doesn't guard the guardrails stack; termination protection does that. Until the
deploy on 2026-10-22 this entry described exports, which no stack here uses.
*(PR `1-org-accounts`; corrected in `1-deploy-org-accounts`)*

The first reference between regions is step 7's: `HarpguruCertificate`, in `us-east-1`, reads
the hosted zone's ID from `HarpguruDns`'s output in London, with `Fn::GetStackOutput` naming
the region. It is the output `HarpguruMailCanary` already reads in the same region, so
`HarpguruDns` didn't change. Step 8 added a second, the other way: `HarpguruSite`, in London,
reads the certificate's ARN from `us-east-1`, and `HarpguruCertificate` gained one output for it.
*(PRs `1-certificate`, `1-site`)* Phase B's step 2 adds two in London: `HarpguruGitHub` reads
the pages bucket's ARN and the distribution's ID from `HarpguruSite`, which gained an output
for each. *(PR `1-deploy-role`)*

Phase B's step 3 adds `HarpguruRequestLogsEdge`, in `us-east-1`, which reads the distribution's
ID from `HarpguruSite`'s existing output, so London gained no output for it. The logs bucket it
writes to taught a rule: many CDK constructs, `Bucket` among them, refuse to be used from
**another region or account** unless their **physical name**, their real name in AWS, is known
when CDK synthesises; otherwise `cdk synth` fails with `CannotUseCrossEnvironment`. The rule is
meant for other accounts, where no reference can reach, and CDK applies it to other regions too.
The distribution's ID needed no such thing, because `Distribution` builds its ARN from the ID,
which crosses as an ordinary weak reference. `bucketName: PhysicalName.GENERATE_IF_NEEDED` makes
CDK derive a stable name from the stack and the construct's path, which the other stack then
holds as a plain string. *(PR `1-request-logs`)*

**Say it:** "A strong reference locks the producer while it's consumed; a weak one just reads
its output at deploy time, so stability has to come from somewhere else, like termination
protection."

**See it:** the cross-region one:
`aws cloudformation get-template --stack-name HarpguruCertificate --region us-east-1 --profile harpguru --query 'TemplateBody.Resources.Certificate4E7ABB08.Properties.DomainValidationOptions[0].HostedZoneId'`.
The same-region one:
`aws cloudformation get-template --stack-name HarpguruAccounts --query 'TemplateBody.Resources.Harpguru.Properties.ParentIds'`.
The output it reads, with no export name:
`aws cloudformation describe-stacks --stack-name HarpguruGuardrails --query 'Stacks[0].Outputs'`.

#### Environments

**What:** in CDK, an environment is an **account plus a region**. A stack pinned to an
environment can use account-specific features, such as looking up an existing hosted zone.
A stack without one is "environment-agnostic": a single template that can be deployed
anywhere, but can't do those lookups.

**Here:** every stack is pinned, and no account ID is committed. The region is written in the
code. The management account's stacks take their account from `CDK_DEFAULT_ACCOUNT`, which the
CLI fills in from your SSO login. The workload account's stacks, from step 6, are pinned to
its ID, read from the gitignored `deploy.local.json`, and deployed with `--profile harpguru`.
Taking that account from the login too would mean a forgotten `--profile` quietly deploys
them to the management account; pinned, CDK refuses instead, because the management
account's credentials can't use the workload account's bootstrap roles. *(PR `1-cdk-app`; the
workload account's pin from `1-dns-zone`)*

**Say it:** "Pin a stack to the account it belongs in, so the wrong credentials fail loudly
instead of deploying somewhere else."

**See it:** `cd infra && cdk ls --long` shows each stack's `aws://<account>/<region>`.

#### CDK bootstrap

**What:** a one-off setup per account and region, done with `cdk bootstrap`. It creates the
`CDKToolkit` stack, which holds an S3 bucket and an ECR repository for uploaded files and
container images, plus the IAM roles CDK assumes to deploy.

**Here:** the management account was bootstrapped in `eu-west-2` on 2026-08-28, and in
`us-east-1` on 2026-11-05, for step 4c's GuardDuty stack there. The workload
account was bootstrapped in **both** `eu-west-2` and `us-east-1` on 2026-10-22, in step 5,
because the certificate stack, `HarpguruCertificate`, lives in `us-east-1`. Two defaults were kept. CloudFormation's
execution role, which actually creates resources, has `AdministratorAccess` in the account, so
anyone allowed to deploy is in effect an admin there, still inside the SCPs. And no other
account is trusted to deploy, because deploys run as me through the `harpguru` profile; a CI
pipeline would need `--trust`. Bootstrap doesn't take tags from the app, so the workload
account's bootstraps, and the management account's in `us-east-1`, were given the project's
three as tags (`--tags`, or `-t` for short, the form that worked in step 4c); the management
account's first is untagged.

**Say it:** "Bootstrap is per account and per region, so a stack in a second region needs a
second bootstrap."

**See it:**
`aws cloudformation describe-stack-resources --stack-name CDKToolkit --region us-east-1 --profile harpguru --query 'StackResources[].ResourceType'`
lists the bucket, repository, roles and parameter in the workload account's second region.

#### Tags and cost allocation tags

**What:** tags are key–value labels on resources. **Cost allocation tags** are tags you
**activate** in the management account's billing settings, so that billing can split costs
by them. Activation isn't automatic, and a key can only be activated once a resource carries
it. Costs before activation aren't split unless you request a **backfill**, which reaches
back up to 12 months.

**Here:** every resource gets `project=harpguru`, `repository=harpguru-cloud` and
`managed-by=cdk`, applied once at the app root. The exceptions are L1 resources that CDK
can't tag, such as the budget, which set them by hand (see
[L1 and L2 constructs](#l1-and-l2-constructs)). `project` was activated on 2026-10-22, so "what does Harp Guru cost?" is one filter in Cost Explorer.
Activation only splits costs from that day on. The tagging is in PR `1-cdk-app`.

**Say it:** "Tag at the app root so nothing is missed, and activate the cost allocation tag
early; anything earlier needs a backfill."

**See it:** `aws ce list-cost-allocation-tags --region us-east-1 --query 'CostAllocationTags[].[TagKey,Status]'`.
It shows `project` as `Active`, and `repository` and `managed-by` as `Inactive`, beside
CloudFormation's own automatic tags. A key only appears there once a resource carries it.
Cost Explorer splits by it a day or so after activation.

### DNS

#### Route 53 hosted zones and delegation

**What:** a hosted zone is the set of DNS records for one domain, served by four Route 53
nameservers that AWS picks when the zone is made. A zone answers nothing until the domain is
**delegated** to it: the registrar's record of the domain's nameservers is changed to the
zone's four. Registration and DNS hosting are separate things, so the domain can stay
registered somewhere else. A **transfer** is the other route: it moves the registration itself
to a new registrar, such as Route 53 Domains, a process run through both registrars. This
project only needs AWS to answer for the domain, not to own its registration, so it delegates. A public hosted zone costs $0.50 a month.

Three terms come with it. An **NS** (name server) record names the servers that answer for a
domain. It appears twice: in the parent zone, here `.com`, where the registrar puts it and which
is what delegation changes; and at the top of the zone itself, which Route 53 writes. An
**SOA** (start of authority) record, one per zone, says which server is primary, and holds the
timers other servers use, including how long to remember that a name does *not* exist. A
**TTL** (time to live) on any record is how many seconds a resolver may cache the answer before
asking again. That is why a change is never instant: the `.com` zone hands out its delegation
with a two-day TTL, so after a nameserver switch some resolvers keep asking the old servers for
up to two days.

**Here:** `HarpguruDns` holds the `harpguru.com` zone, in the workload account. Before anything
moves, it carries the two records mail needs, `MX 10 mail.harpguru.com` and `mail.harpguru.com A`
Heart's mail host, because once delegated, the zone is the only thing answering, and a record
missing from it stops existing. The registration stays with Heart, and the nameserver switch is
made by hand in Heart's panel. **The switch was made on 2026-10-27**, and Google's public DNS
was asking Route 53 within minutes, not days. Heart's nameservers went on answering for the
domain with the same records, so for a while two paths were live and a mail test passed either
way: only a sender whose DNS had already moved, here Gmail, tested the new zone. The zone is `Retain` and the stack termination protected: a
replacement zone would come with four new nameservers. Route 53 adds the zone's own `NS` and
`SOA` records itself, so the deployed zone holds four record sets, not two. *(PR `1-dns-zone`)*

**Say it:** "Delegate rather than transfer: point the registrar at the zone's nameservers, and
copy every live record in first, because delegation replaces the whole zone, not just the
records you meant to change."

**See it:** the zone and its nameservers:
`aws route53 list-hosted-zones-by-name --dns-name harpguru.com --profile harpguru --query 'HostedZones[].[Name,Id,ResourceRecordSetCount]'`,
then the records with
`aws route53 list-resource-record-sets --profile harpguru --hosted-zone-id $(aws route53 list-hosted-zones-by-name --dns-name harpguru.com --profile harpguru --query 'HostedZones[0].Id' --output text) --query 'ResourceRecordSets[].[Name,Type]'`.
What the zone would answer, before anything points at it:
`aws route53 test-dns-answer --profile harpguru --hosted-zone-id $(aws route53 list-hosted-zones-by-name --dns-name harpguru.com --profile harpguru --query 'HostedZones[0].Id' --output text) --record-name harpguru.com --record-type MX --output text`.
Without `--profile harpguru` these ask the management account, and `test-dns-answer` fails
with `AccessDenied` rather than saying the zone is elsewhere.
Who the internet asks today: `curl -s 'https://dns.google/resolve?name=harpguru.com&type=NS'`.

### Certificates

#### ACM certificates and DNS validation

**What:** ACM (AWS Certificate Manager) issues the TLS certificates that let a site serve
HTTPS. A public certificate used through an AWS service such as CloudFront is free, and its
private key never leaves ACM. Before issuing, ACM must see proof that you control each
name on the certificate. With **DNS validation**, it gives one `CNAME` record per name, and
issues once the public DNS answers with it. The records then have to stay: ACM renews the
certificate by itself, well ahead of expiry, by checking them again, as long as the
certificate is in use by a service.

**Here:** `HarpguruCertificate`, in the workload account in `us-east-1`, because CloudFront
only takes certificates from there (see [Regions](#regions)). One certificate covers
`harpguru.com` and `www.harpguru.com`. `www` will only redirect to the apex, but the redirect
comes after the TLS handshake, so `www` needs a valid certificate too. Given the zone's ID,
CloudFormation writes the validation records into `HarpguruDns`'s zone itself, outside any
template, and the stack only finishes once the certificate is issued. No `CAA` record exists,
so any CA may issue, ACM included; if one is ever added, it must allow `amazon.com`, or
renewals will fail. Deployed 2026-11-06: issued about two and a half minutes after it was
requested, valid for 198 days, and shown as `INELIGIBLE` for renewal until step 8's CloudFront
used it. Since step 8's deploy, the same day, it is `InUse` and `ELIGIBLE`. *(PR `1-certificate`)*

**Say it:** "DNS validation is what makes ACM hands-off: the record that proved control
once keeps proving it at every renewal, so nobody has to remember an expiry date."

**See it:** the certificate, its status and its expiry:
`aws acm list-certificates --region us-east-1 --profile harpguru --query 'CertificateSummaryList[].[DomainName,Status,NotAfter,InUse,RenewalEligibility]'`.
The validation records ACM asked for:
`aws acm describe-certificate --region us-east-1 --profile harpguru --certificate-arn $(aws acm list-certificates --region us-east-1 --profile harpguru --query 'CertificateSummaryList[0].CertificateArn' --output text) --query 'Certificate.DomainValidationOptions[].[DomainName,ValidationStatus,ResourceRecord.Name]'`.

### Serving the site

#### CloudFront distributions, behaviours and caching

**What:** CloudFront is AWS's CDN (content delivery network): hundreds of edge locations that
answer a visitor from nearby, keeping copies of what an **origin**, such as an S3 bucket,
returns. A **distribution** is one CloudFront configuration, reached at its own
`d….cloudfront.net` name and at any **alternate domain names** it holds a certificate for.
Its **cache behaviours** match request paths, such as `/t/*`, to an origin and a set of
rules; the **default behaviour**, `*`, takes whatever no other one matches. A cached copy
lives until its TTL runs out, or until an **invalidation** tells every edge to drop it. The
first 1,000 invalidation paths each month are free, and `/*` counts as one. A **price class**
limits which edges serve: `PriceClass_100` uses North America and Europe's only, the cheapest.
CloudFront is a global service, and its free tier, 1 TB and 10 million requests a month,
doesn't expire.

**Here:** `HarpguruSite`, step 8, holds one distribution for `harpguru.com` and
`www.harpguru.com`, with the certificate from `HarpguruCertificate`. That is why the
certificate lives in `us-east-1`: CloudFront takes no other region's. The stack itself is
in London, beside the zone, and reads the certificate's ARN across regions as a weak
reference. The default behaviour serves the site's bucket. Phase B's step 1 puts four
behaviours ahead of it, on the same distribution rather than more: `/w/*`, `/t/*`, `/s/*` and
`/e/*`, all served from a second bucket, `Pages`, which `harpguru`'s workflow fills. That is
two **origins** behind one distribution. HTTP is redirected to HTTPS, `/` serves `index.html`,
and a missing file in either bucket gets `/404.html` with a 404. A deploy that changes the
site's files invalidates `/*` once, after they are all in.

**Say it:** "One distribution, several behaviours: each path pattern picks its own origin and
caching, and the default behaviour catches the rest, so a whole site stays behind one
certificate and one domain."

**See it:** the distribution:
`aws cloudfront list-distributions --profile harpguru --query 'DistributionList.Items[].[Id,DomainName,Aliases.Items,PriceClass,Status]'`.
Its behaviours, each path pattern with the origin it is sent to:
`aws cloudfront get-distribution-config --profile harpguru --id $(aws cloudformation describe-stacks --stack-name HarpguruSite --profile harpguru --query "Stacks[0].Outputs[?OutputKey=='DistributionId'].OutputValue" --output text) --query 'DistributionConfig.CacheBehaviors.Items[].[PathPattern,TargetOriginId]'`.
A response's trip through the cache, where `x-cache` says `Hit` or `Miss` and `x-amz-cf-pop`
names the edge that answered:
`curl -sI https://harpguru.com/ | grep -iE '^(x-cache|age|x-amz-cf-pop):'`. Run it twice.

#### Cache policies and the cache key

**What:** a **cache policy** says what goes into a behaviour's **cache key**, the identity
CloudFront stores a response under, and how long copies live. The path is always in the key;
the policy adds any of the query string, headers and cookies. Anything left out of the key
doesn't make a new cached copy, and, under the same policy, isn't sent to the origin either.
A key that holds too much splits one page into many copies and lowers the hit rate. AWS
publishes **managed** policies; `CachingOptimized` keys on the path alone, and keeps copies a
day unless the origin's `Cache-Control` says otherwise. A cache policy's companion, the
**origin request policy**, sends values to the origin without putting them in the key.

**Here:** every behaviour uses `CachingOptimized`, the default behaviour included, where it was
already CDK's default. It matters for the widget's pages from Phase B's step 1: a page's
configuration is in its query string, which only the page's own script reads, so
`/t/country?k=C` and `/t/country?k=D` are one cached copy, and S3 never sees the query. The
request logs, since Phase B's step 3, still record it, in `cs-uri-query`: their smoke test finds
its marker there. The cache key is made after the viewer-request function has run, so every
`/s/` path, mapped to `/s/index.html`, also shares one copy.

**Say it:** "The cache key should hold only what changes the response. Static pages that read
their own query string in the browser key on the path alone, so a thousand variants are one
cached object."

**See it:** the managed policy's key and TTLs:
`aws cloudfront get-cache-policy --id 658327ea-f89d-4fab-a63d-7e88639e58f6 --profile harpguru --query 'CachePolicy.CachePolicyConfig.{Name:Name,DefaultTTL:DefaultTTL,QueryStrings:ParametersInCacheKeyAndForwardedToOrigin.QueryStringsConfig.QueryStringBehavior}'`.
The query string left out of the key, once a tuning page is there: run
`curl -s -o /dev/null https://harpguru.com/t/country?k=C`, then
`curl -sI https://harpguru.com/t/country?k=D | grep -i '^x-cache:'`, which says `Hit` or
`RefreshHit` (see the next entry). `infra/scripts/smoke-pages.sh` does the same with a
placeholder.

#### `Cache-Control` from the origin, and revalidation

**What:** within the cache policy's minimum and maximum TTLs, CloudFront keeps a copy as long as
the object's own `Cache-Control` says, set as metadata when it is uploaded to S3. A long
`max-age` with `immutable` suits a file whose name holds a hash of its contents: a new version is
a new name, so the old copy never needs dropping. `no-cache` means "check before reusing", not
"don't keep": under a policy whose minimum TTL is above zero, CloudFront holds the copy for that
minimum, then asks the origin whether it changed. An unchanged object comes back as
`304 Not Modified`, with no body, and the response says `x-cache: RefreshHit`. With a minimum of
zero, `no-cache` isn't cached at all.

**Here:** `harpguru`'s deploy workflow sets both on upload, since its first run on 2026-11-11:
the bundle under `/w/` is `public, max-age=31536000, immutable`, a year, and every page is
`no-cache`. `CachingOptimized`'s minimum TTL is one second, so a page is reused for a second,
then revalidated with S3, which keeps a deploy visible at once even before its invalidation of
`/t/*`, `/s/*` and `/e/*` finishes. Browsers follow the same headers, so a returning visitor
re-checks the small page and keeps the 1.8 MB bundle. *(Seen live in PR `1-aasa-browser-marker`)*

**Say it:** "Hashed assets are cached for a year as immutable, and the HTML that names them is
no-cache, so CloudFront revalidates it with a cheap 304 and a deploy shows immediately."

**See it:** the metadata on the objects:
`aws s3api head-object --profile harpguru --bucket "$(aws cloudformation describe-stacks --stack-name HarpguruSite --profile harpguru --query "Stacks[0].Outputs[?OutputKey=='PagesBucketName'].OutputValue" --output text)" --key t/country/index.html --query CacheControl`.
At the edge: `curl -sI https://harpguru.com/t/country | grep -iE '^(cache-control|x-cache):'`,
run twice a few seconds apart, where the second says `RefreshHit`.

#### Origin Access Control (OAC)

**What:** the way CloudFront reads a **private** S3 bucket. CloudFront signs each request
to the bucket, and the bucket policy allows `s3:GetObject` to the service principal
`cloudfront.amazonaws.com`, with an `AWS:SourceArn` condition naming one distribution. The
bucket stays fully blocked from public access, so the only way to its files is through
that distribution, its headers and its HTTPS. It replaced **OAI** (Origin Access Identity),
the older mechanism, which can't sign for buckets encrypted with KMS keys.

**Here:** the site's bucket in step 8, and the widget pages' bucket from Phase B's step 1, each
with an OAC of its own. CDK's `S3BucketOrigin.withOriginAccessControl` makes the OAC and writes
the policy statement. It is the confused-deputy guard from
[S3 buckets](#s3-buckets-bucket-policies-and-lifecycle-rules) again: a grant to CloudFront
alone would let any distribution, in any account, read the bucket. CloudFront isn't granted
`s3:ListBucket`, so S3 answers a missing file with 403, not 404, and the distribution turns
both into its own 404 page.

**Say it:** "The bucket is private, and its policy lets in CloudFront only on behalf of my
distribution, so the CDN is the one way in."

**See it:** `aws cloudfront list-origin-access-controls --profile harpguru --query 'OriginAccessControlList.Items[].[Name,SigningBehavior,OriginAccessControlOriginType]'`,
the bucket's policy with
`aws s3api get-bucket-policy --profile harpguru --bucket $(aws cloudformation describe-stacks --stack-name HarpguruSite --profile harpguru --query "Stacks[0].Outputs[?OutputKey=='BucketName'].OutputValue" --output text) --query Policy --output text | jq`,
and the bucket refusing a direct request:
`curl -sI https://$(aws cloudformation describe-stacks --stack-name HarpguruSite --profile harpguru --query "Stacks[0].Outputs[?OutputKey=='BucketName'].OutputValue" --output text).s3.eu-west-2.amazonaws.com/index.html | head -1`.

#### Response headers policies

**What:** a CloudFront setting that adds headers to responses on their way to the viewer,
such as the security headers browsers act on, with no code. **HSTS** (`Strict-Transport-Security`)
tells a browser to use only HTTPS for the site for a period; **CSP** (`Content-Security-Policy`)
lists where a page may load scripts, styles and images from; `X-Frame-Options` and
`frame-ancestors` stop other sites framing it; `X-Content-Type-Options: nosniff` stops a
browser guessing a file's type. Managed policies exist, and a custom one can say exactly what
this site needs. There is no charge.

**Here:** `harpguru-security-headers`, on the site's default behaviour in step 8. HSTS for a
year, without subdomains, which it can't speak for, and without the preload list, which is
slow to leave. The CSP allows only the site's own images and styles, since the page has no
scripts. A response headers policy rather than a CloudFront Function, a decision recorded on
2026-09-26: fixed headers are configuration, so there's nothing to test and nothing to pay per
request.

Phase B's step 1 adds two more. `harpguru-pages-headers`, on `/w/*`, `/t/*` and `/s/*`, and
`harpguru-embed-headers`, on `/e/*`, share HSTS, `nosniff` and the referrer policy, and allow
the widget's own scripts and its run-time styles. They differ in framing: the pages refuse it
outright, and the embeds leave `X-Frame-Options` out, since it can name no list, and send
`frame-ancestors 'self'` plus the partners in `infra/lib/partners.ts`. A browser then shows an
embed only inside those sites' pages. The list starts empty.

**Say it:** "Security headers that never vary are configuration, so they go in a response
headers policy; code at the edge is for logic that depends on the request."

**See it:** the policies:
`aws cloudfront list-response-headers-policies --type custom --profile harpguru --query 'ResponseHeadersPolicyList.Items[].ResponseHeadersPolicy.ResponseHeadersPolicyConfig.Name'`.
The headers a response carries:
`curl -sI https://harpguru.com/ | grep -iE '^(strict-transport-security|content-security-policy|x-frame-options|x-content-type-options|referrer-policy):'`.
The same for `https://harpguru.com/e/` shows the embed policy once an embed is there. Until
then it returns the 404 page, carrying the default behaviour's headers rather than the embed
policy's: an error page takes the policy of the behaviour that serves the error page's own
path, `/404.html`.

#### CloudFront Functions

**What:** small JavaScript functions that CloudFront runs at the edge, on a viewer's request
before the cache is checked, or on the response on its way back. They can rewrite a URL, read
headers, or answer at once, as with a redirect. They're limited: under a millisecond of
compute, no network, no file system, 10 KB of code. **Lambda@Edge** is the heavier alternative, which can
call other services and see the origin's side, at many times the price and latency. Two
million Function invocations a month are free.

**Here:** `harpguru-viewer-request`, on every viewer request, on every behaviour. It answers
`www.harpguru.com` with a 301 to the same path and query string on the apex, and passes the
apex's own files through, so its `.well-known` files are never redirected. From Phase B's step
1 it also maps the widget's paths to the objects that hold them: any `/s/` or `/e/` path to
that path's one shell, and `/t/<tuning>` to `/t/<tuning>/index.html`. That is the index
document S3's website hosting would give, which can't sit behind OAC. A behaviour takes only
one viewer-request function, so the redirect and the mapping are one function. Its code is
`infra/lib/functions/viewer-request.js`, which the unit tests also run. Until step 1 it was
`harpguru-www-redirect`, which did the redirect alone and ran on the default behaviour only.
Phase D's geo-aware links are the other planned use. Deployed 2026-11-06: CloudFront passes
query string values still encoded, so they reach the apex unchanged.

**Say it:** "CloudFront Functions are for cheap, per-request logic at the edge, like redirects
and URL rewrites; anything needing the network or more time is Lambda@Edge."

**See it:** `aws cloudfront describe-function --name harpguru-viewer-request --stage LIVE --profile harpguru --query 'FunctionSummary.[Name,FunctionMetadata.Stage,FunctionConfig.Runtime]'`.
Without `--stage LIVE` it shows `DEVELOPMENT`, the stage a change is tested in before it is
published; CloudFront serves `LIVE`. The function running, without a browser:
`curl -sI 'https://www.harpguru.com/s/x?a=1' | grep -iE '^(HTTP|location)'`.

#### Route 53 alias records

**What:** a Route 53 record that points at an AWS resource, such as a CloudFront
distribution, instead of holding addresses. Route 53 looks up the resource's current addresses
and answers with them, as an ordinary `A` or `AAAA` record. Unlike a `CNAME`, an alias works at
the zone apex, where DNS allows no `CNAME`, and queries for one pointing at an AWS resource
cost nothing.

**Here:** step 8 adds four: an `A` (IPv4) and an `AAAA` (IPv6) for each of `harpguru.com`
and `www.harpguru.com`, all aliases of the distribution. Before them, the apex had no address
at all after the nameserver switch.

**Say it:** "An alias record is how the bare domain points at CloudFront, because a CNAME is
illegal at the apex, and Route 53 doesn't charge for the lookups."

**See it:** `aws route53 list-resource-record-sets --profile harpguru --hosted-zone-id $(aws route53 list-hosted-zones-by-name --dns-name harpguru.com --profile harpguru --query 'HostedZones[0].Id' --output text) --query 'ResourceRecordSets[?AliasTarget].[Name,Type,AliasTarget.DNSName]'`,
and what the internet gets back: `curl -s 'https://dns.google/resolve?name=harpguru.com&type=A' | jq '.Answer'`.

### Mail

#### SES identities, the sandbox and DKIM

**What:** SES (Simple Email Service) sends email. It sends only as an **identity** you have
verified: a whole domain, or a single address. A new account starts in the **sandbox**, per
region, where it may also only send **to** verified identities, at most 200 a day. **DKIM**
(DomainKeys Identified Mail) signs each message; the receiving server checks the signature
against public keys published in the sender's DNS, which is how it knows the mail really came
from the domain. With **Easy DKIM**, SES holds the keys and you publish three `CNAME` records.

**Here:** step 6a's `HarpguruMailCanary` makes harpguru.com an identity, and CDK writes its
three DKIM records into the zone. The forwarding address is an identity too, verified by a
click, so the canary can stay in the sandbox: the domain covers `contact@` as a recipient.
*(PR `1-mail-canary`)*

**Say it:** "Verify the domain, not the address, and publish DKIM: receivers trust signed mail,
and the sandbox is fine for as long as you only mail yourself."

**See it:** after the deploy,
`aws sesv2 get-email-identity --email-identity harpguru.com --profile harpguru --query '[VerifiedForSendingStatus,DkimAttributes.Status,DkimAttributes.Tokens]'`,
and `aws sesv2 get-account --profile harpguru --query '[ProductionAccessEnabled,SendQuota]'`,
where `false` means the sandbox.

#### EventBridge Scheduler and universal targets

**What:** runs an action on a schedule, once or on a `cron` or `rate`, in a time zone you
choose, so a 9am schedule stays 9am through the clock change. A **universal target** lets it
call almost any AWS API action directly, such as SES's `SendEmail`, with no Lambda function in
between. It acts through an IAM role you give it.

**Here:** step 6a's two Wednesday-morning schedules each call `sesv2:sendEmail`. CDK guesses the
role's permission from the service name, as `sesv2:sendEmail`, but IAM names it
`ses:SendEmail`, so the stack writes it out. *(PR `1-mail-canary`)*

**Say it:** "If all a schedule does is make one API call, a universal target replaces the
Lambda: less code, nothing to patch, and the permission is exactly that one action."

**See it:** after the deploy,
`aws scheduler list-schedules --profile harpguru --query 'Schedules[].[Name,State]'`, then
`aws scheduler get-schedule --name <name> --profile harpguru --query '[ScheduleExpression,ScheduleExpressionTimezone,Target.Arn]'`.

### Audit and detection

SCPs **prevent**. The three services below **record and detect**, and the last entry is how
GuardDuty's findings reach a person.

#### CloudTrail

**What:** a log of API calls: who called what, when, from where, and whether it worked.
Console clicks are API calls too. **Event history**, the last 90 days of management events
in each region, is always on and free. A **trail** is what you add to keep events longer, in
S3, across all regions and accounts.

**Here:** step 4a's `HarpguruTrail`, in the management account, holds an **organisation
trail**, `harpguru-org-trail`: one trail covering every account and every region, management
events only, writing to an S3 bucket that keeps logs for a year. **Management events** are calls
that change or describe resources, such as creating a bucket; **data events** are calls on what
is inside them, such as reading an object, charged per event, and left off. One org trail, rather
than a trail made in each account, means a new account is covered from the start, and an admin
inside a member account can't stop it. It's the record you'd check to
find out who changed that DNS record. **Log file validation** adds a signed digest file every
hour, so you can prove later that no log was altered or deleted. A member account sees the
trail but can't change or stop it, which is why no SCP is needed to protect it. GuardDuty,
step 4c, reads the same events. *(PR `1-org-trail`)*

**Say it:** "Event history gives you 90 days for free; an org trail gives durable, central
retention that member accounts can't switch off."

**See it:** `aws cloudtrail lookup-events --max-results 5 --query 'Events[].[EventTime,EventName,Username]'`
works with no trail at all. After the deploy:
`aws cloudtrail get-trail-status --name harpguru-org-trail --query '[IsLogging,LatestDeliveryTime]'`,
and from the workload account,
`aws cloudtrail describe-trails --profile harpguru --query 'trailList[].[Name,IsOrganizationTrail,HomeRegion]'`.

#### S3 buckets, bucket policies and lifecycle rules

**What:** S3 stores objects in **buckets**. A **bucket policy** is a resource policy: it is
attached to the bucket and says who may do what to it, including services such as CloudTrail.
**Block Public Access** overrides any policy that would make the bucket public. A **lifecycle
rule** deletes or moves objects once they reach a given age, without anything running.

**Here:** the trail's bucket in step 4a. Public access is blocked, it accepts only TLS, and its
policy lets `cloudtrail.amazonaws.com` write under `AWSLogs/`, but only for this trail. That
last part is an `aws:SourceArn` condition naming the trail. A grant to a service principal
trusts that service acting for **anyone**, and the condition narrows it to acting for this
trail: the guard against the **confused deputy**, a trusted service tricked into acting for
someone else. Here the path already does most of that work, since CloudTrail writes under the
trail's own account ID and the policy grants only ours; the condition is the second lock AWS
recommends. CDK adds it to the Organization's statement but not to the management account's own,
so the stack adds it there. Config's bucket, in step 4b, uses `AWS:SourceAccount` instead, as
the Config guide recommends: it narrows each grant to Config acting for this account, rather
than for one named resource. A lifecycle rule deletes logs after 365 days. Step 8's site bucket
meets the same ideas again, with CloudFront as the reader; see [Origin Access
Control](#origin-access-control-oac). Phase B's step 3 adds a bucket for the site's request
logs, which uses both conditions, as the CloudWatch Logs guide's statements do:
`aws:SourceAccount`, so only deliveries for this account may write, and `aws:SourceArn`, so only
its one delivery source may, not another delivery made in the same account. Its lifecycle rule
deletes each file after 90 days, chosen when the logs held IP addresses, which they have not
since 2026-11-27; see [CloudFront standard
logs](#cloudfront-standard-logs-and-vended-log-delivery). *(PRs `1-org-trail`, `1-site`,
`1-request-logs`)*

**Say it:** "An identity policy says what a principal may do; a bucket policy says who may
touch this bucket. A service like CloudTrail has no identity in your account, so a resource
policy is how you let it in, and `aws:SourceArn` keeps it to your resource, not anyone's."

**See it:** after the deploy, `aws s3api get-bucket-policy --bucket <bucket> --query Policy --output text | jq`
and `aws s3api get-bucket-lifecycle-configuration --bucket <bucket>`, with the bucket's name
from `aws cloudtrail describe-trails --query 'trailList[0].S3BucketName' --output text`.

#### Config

**What:** a record of how each resource is **configured** over time, where CloudTrail records
**actions**. It can also check resources against rules, such as "no public S3 buckets".

**Here:** `HarpguruConfig` and `HarpguruConfigEdge` turn it on in the workload account, in
London and `us-east-1`, each with a **configuration recorder** (what to record) and a
**delivery channel** (where to send it), both named `default`; there can be one of each per
region. Recording is **daily** rather than continuous: Config charges for each configuration
item it records, and a daily item is written only if the resource changed that day. Both
deliver to one bucket in London. IAM's users, groups, roles and policies are the same in every
region, so only London records them. Route 53 zones and CloudFront distributions are recorded
only in `us-east-1`, which is one reason to record there at all. So, it turned out, is the SAML
provider that Identity Center made in IAM, which the switch for global types doesn't cover. The
first history files, seen on 2026-11-03, showed both regions delivering and the hosted zone in
`us-east-1` only. The `harpguru-protect-config` SCP stops anyone but a CDK deploy from turning
it off. The first deploy deadlocked: CloudFormation doesn't count a recorder as created until
it is recording, which needs the channel, so the channel mustn't be made to wait for the
recorder. *(PR `1-config`)*

**Say it:** "CloudTrail tells you who did it; Config tells you what the resource looked like
before and after."

**See it:** `aws configservice describe-configuration-recorder-status --profile harpguru --region us-east-1`
shows whether it's recording and when it last did. After a day,
`aws configservice list-discovered-resources --resource-type AWS::Route53::HostedZone --profile harpguru --region us-east-1`
finds the hosted zone, which London's recorder never will.

#### GuardDuty

**What:** threat detection you switch on and read. It analyses CloudTrail, DNS queries and
network flow data, reading them directly without you turning those logs on, and raises
**findings**. A finding is one suspected threat: its type, a severity from low to critical, the
resource involved and the evidence. Examples include credentials used from an unusual place,
calls to known crypto-mining domains, and someone probing permissions. A detector only watches
its own region, so every region where something could happen needs one; here the region lock
leaves two.

A **detector** is GuardDuty switched on in one account and one region, and there can be only
one per account per region. **Protection plans** extend it to S3 data events, EKS, RDS logins,
Lambda's network traffic and malware scans of EC2 disks; each is charged only for what it
scans.

**Here:** step 4c's `GuardDutyStack` holds one detector, deployed four times: each account,
in London and `us-east-1`. The management account is watched too, because it holds the
Organization and the login. The detectors are **standalone**: with two accounts, letting one
account manage GuardDuty for the Organization, a **delegated administrator**, adds more than
it saves. The protection plans are left to GuardDuty's defaults, which on 2026-11-05 turned on
S3, EKS audit logs, EBS malware scans, RDS logins and Lambda's network traffic, and left
runtime monitoring off; only S3 has anything to scan here. Each detector emails its findings,
as in [EventBridge rules and SNS topics](#eventbridge-rules-and-sns-topics), and in the
workload account the `harpguru-protect-guardduty` SCP stops anyone but a CDK deploy from
suspending it or silencing it in the ways it lists; step 4d of the plan names the two it
leaves open, the unsubscribe link and archiving a finding by hand. Each detector is free for its first 30 days, then pennies at this
volume. GuardDuty creates two service-linked roles of its own in each account.
*(PR `1-guardduty`)*

**Say it:** "Prevention with SCPs, detection with GuardDuty; you want both, because
prevention is never complete."

**See it:** `aws guardduty list-detectors --profile harpguru` gives the London detector's ID;
`aws guardduty get-detector --detector-id <id> --profile harpguru` shows which protection plans
are on, and `aws guardduty list-findings --detector-id <id> --profile harpguru` lists what it
has raised, among them the three sample findings of 2026-11-05.

#### EventBridge rules and SNS topics

**What:** AWS services announce what happens in an account as **events** on its default
**event bus**, in each region. An EventBridge **rule** matches events by a pattern, such as
"every GuardDuty finding", and sends each match to a **target**, optionally reshaped by an
**input transformer**. An SNS **topic** is a named channel that copies each message to its
**subscriptions**: email, SMS, a queue or a function. An email subscription only receives once
its owner clicks the link in a confirmation email, so nobody can sign an address up for mail it
didn't ask for.

**Here:** step 4c's `GuardDutyStack` has a rule, `harpguru-guardduty-findings`, that turns each
finding into a few readable lines and sends them to a topic of the same name, which emails the
budget's address. GuardDuty only sends to the bus in its own account and region, so there are
four of each. The topic's policy lets EventBridge publish only for that rule, conditioned on
`aws:SourceArn`; CDK's default lets EventBridge publish for any rule, in any account. AWS
services' events on the default bus are free, as are the first thousand emails a month.
*(PR `1-guardduty`)*

**Say it:** "Detection nobody reads is no detection: route findings to a person, with a rule
on the event bus, rather than waiting for someone to open the console."

**See it:** `aws events describe-rule --name harpguru-guardduty-findings --profile harpguru`,
`aws events list-targets-by-rule --rule harpguru-guardduty-findings --profile harpguru`, and
`aws sns list-subscriptions --profile harpguru --query 'Subscriptions[].[TopicArn,Protocol,SubscriptionArn]'`,
where a `SubscriptionArn` of `PendingConfirmation` hasn't been clicked yet.

---

## Phase B — The public harpface

### Identity for CI

#### IAM OIDC federation

**What:** a way for a machine outside AWS to get temporary credentials with no access key. An
**OIDC** (OpenID Connect) **identity provider** in IAM names an outside issuer of signed tokens,
such as GitHub's `token.actions.githubusercontent.com`, and the **audiences** it accepts. A role
whose **trust policy** names that provider as a `Federated` principal can be assumed with
`sts:AssumeRoleWithWebIdentity`: the caller presents a token, STS checks its signature against
the issuer's published keys, and the trust policy's conditions test its **claims**. For GitHub,
`aud` is who the token is for, and `sub` says which repo and job asked: a branch, a tag, a pull
request or, as here, an **environment**. A role has two policies: the trust policy says who may
become it, and its permissions policies say what it may then do.

**Here:** Phase B's step 2, `HarpguruGitHub`, holds the provider, with `sts.amazonaws.com` as
its one audience, and the role `harpguru-pages-deploy`. Its trust policy accepts only
`repo:js-jslog/harpguru:environment:harpguru.com`, with `StringEquals`, so no wildcard reaches
the subject: `StringLike` with `repo:js-jslog/harpguru:*` would admit any branch, pull request
or environment of the repo, so anyone able to push a branch could deploy. An environment rather
than a branch: its protection rules in GitHub decide who may deploy. The role may list, put and
delete in the pages bucket, abort a failed multipart upload so its parts aren't left billed, and
invalidate the one distribution; nothing on the site's own bucket. Sessions last an hour at
most. The provider is one per issuer per account, so Phase F's role for this repo's own deploys
will trust the same one. It is the native `AWS::IAM::OIDCProvider`, given no thumbprint: IAM
records one itself, as the deploy on 2026-11-08 showed, and since July 2023 doesn't use it for
GitHub, checking GitHub's certificate against its own trusted root CAs. CDK's older
`OpenIdConnectProvider` makes a custom resource to do the same job. No charge. *(PR
`1-deploy-role`)*

**Say it:** "CI has no AWS keys: GitHub signs a token saying which repo and environment the job
runs in, and STS swaps it for an hour of a role whose trust policy accepts only that subject."

**See it:** `aws iam list-open-id-connect-providers --profile harpguru`, then
`aws iam get-role --role-name harpguru-pages-deploy --profile harpguru --query 'Role.AssumeRolePolicyDocument'`
for who may assume it, and
`aws iam list-role-policies --role-name harpguru-pages-deploy --profile harpguru` for the name
of its inline policy, to read with `aws iam get-role-policy`. `scripts/smoke-deploy-role.sh`
asks IAM's policy simulator what the role may and may not do. A real assumption, as CloudTrail
recorded it, with the token's subject as the user name; the first was `harpguru`'s deploy of
2026-11-11, and CloudTrail's lookup reaches back 90 days:
`aws cloudtrail lookup-events --profile harpguru --region eu-west-2 --lookup-attributes AttributeKey=EventName,AttributeValue=AssumeRoleWithWebIdentity --query 'Events[].[EventTime,Username]'`.

### Request logs

#### CloudFront standard logs and vended log delivery

**What:** CloudFront writes a line for every request it serves: when, which edge, the path and
query string, the status, the referrer, the viewer's IP address and country, and more. **Standard
logging (v2)** delivers those lines through CloudWatch Logs' **vended logs**, the shared way many
AWS services hand their logs to S3, CloudWatch Logs or Firehose. One delivery is three
resources: a **delivery source**, the thing producing logs, here a distribution and the log type
`ACCESS_LOGS`; a **delivery destination**, where they go and in what format; and a **delivery**
joining the two, with the fields to keep and, for S3, the folder layout. The service principal
`delivery.logs.amazonaws.com` does the writing, so the bucket's policy must admit it. Lines
arrive in files, some time after the request rather than at once: here about 100 seconds. The
older **legacy** logging writes straight to a bucket, but with ACLs, which modern buckets switch off.

**Here:** Phase B's step 3. CloudFront's three resources must be made in `us-east-1`, whatever
the bucket's region, so they are `HarpguruRequestLogsEdge`, and the bucket stays in London in
`HarpguruSite`, with a lifecycle rule deleting each file after 90 days. Gzipped JSON, filed by
day in Hive-style folders, `cloudfront/year=…/month=…/day=…/`, which Phase D's Athena table can
take its partitions from. The fields are CloudFront's defaults, without cookies and with the
country and the matched behaviour's path pattern. From 2026-11-27, Phase B's step 5, they are
also without the viewer's IP address, in all three fields that carry it, `c-ip`,
`x-forwarded-for` and `c-port`: an IP address is personal data, and Phase D counts pages and
countries, not people. A delivery's fields change in place, with no new delivery, and CloudFront
still fills `c-country`, working it out from the address at the edge. What is kept, why and for
how long is in the site's privacy notice, at `/privacy`. The bucket's policy, written by CDK,
admits only this account's one source, `harpguru-request-logs`, and only under `cloudfront/`;
left to itself, the delivery would add its own statement, which the next deploy would remove.
Every setup and embed is a URL, so these lines are what Phase D counts. *(PR `1-request-logs`)*

**Say it:** "CloudFront's logs travel through CloudWatch's vended delivery, a source, a destination
and a delivery joining them, made in us-east-1 but writing to a bucket in any region, and a
lifecycle rule decides how long they are kept. Choosing the fields at source is the cheapest
privacy control there is: an IP address that is never written never needs protecting."

**See it:** what CloudFront can deliver, and its default fields:
`aws logs describe-configuration-templates --service cloudfront --log-types ACCESS_LOGS --region us-east-1 --profile harpguru --query 'configurationTemplates[].[deliveryDestinationType,allowedOutputFormats]'`.
The delivery itself:
`aws logs describe-deliveries --region us-east-1 --profile harpguru`, and just its fields, to
see that no IP field is among them:
`aws logs describe-deliveries --region us-east-1 --profile harpguru --query 'deliveries[].recordFields'`. The newest files:
`aws s3 ls "s3://$(aws cloudformation describe-stacks --stack-name HarpguruSite --profile harpguru --query "Stacks[0].Outputs[?OutputKey=='RequestLogsBucketName'].OutputValue" --output text)/cloudfront/" --recursive --profile harpguru | tail -5`.
`scripts/smoke-request-logs.sh` makes a request and waits for its line.
