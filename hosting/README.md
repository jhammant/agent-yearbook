# Public viewer

The local Python CLI needs no hosting infrastructure. This directory contains the separate viewer for yearbook.hammantlabs.com. All rendering, number formatting, audio synthesis and browser video encoding run on the viewer’s device.

## How requests work

- CloudFront maps the root and the launch alias to a single featured page. The launch edition was shared by its author. Its video and preview images are separate media objects in a private S3 bucket served through CloudFront.
- All full-length Y1 codes share a single cache entry. A CloudFront Function normalizes the request URI before the cache lookup. The browser decodes its original path. There is no write or database read for these views.
- Short codes use one DynamoDB item each. A cache miss reads that item and inserts the validated compact code into the viewer. It never redirects to an arbitrary URL. Identical summaries reuse the same key. The table uses on-demand throughput with limits. Clients can always copy the original full code.
- Only an explicit POST to the link endpoint writes a shortcut. CloudFront signs requests to the IAM-protected Lambda URL. The browser supplies the body digest required by the [Lambda origin access control](https://docs.aws.amazon.com/AmazonCloudFront/latest/DeveloperGuide/private-content-restricting-access-to-lambda.html). The handler accepts the current share format and a fixed origin. A checksum detects common copy errors. It cannot authenticate the claims.
- The viewer loads no tracking scripts. No cookies or viewer IDs are needed. Treat URL paths as public. The distribution and API are separate from the other Hammant Labs sites.

## Packaging

Run these commands at the repository root with Python 3.10 or later.

```bash
python3 hosting/prepare.py
python3 hosting/build.py
```

The first command assembles the CloudFormation template at `dist/stack.yml`. Use this generated template, which embeds the JS handler and share validator. The second writes `dist/viewer/shared.html`. The branded launch page is deliberately separate. Supplying `--feature PATH` reads one approved public Y1 code and writes `dist/viewer/index.html`. Never use a private report or raw aggregate file.

For a separate deployment, replace the site address and branded example in the assets and viewer template. Use a matching ACM certificate in us-east-1 and a Route 53 zone. Deploy the template with the Host, Zone and Certificate parameters and IAM capability. Upload the two HTML shells under `site/` in the output bucket. Put only intentionally public video and cover files in `media/`. Check the distribution before enabling the PublishDns parameter. Invalidate changed pages after updates. The retained bucket and table need independent lifecycle management. AWS hosting incurs usage costs.
