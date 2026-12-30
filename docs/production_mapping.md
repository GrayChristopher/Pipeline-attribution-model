# Production mapping

This prototype does not call Salesforce, HubSpot, or Marketo. The notes below show how a RevOps team would land the same model on a live stack.

All sample records, amounts, win rates, and channel figures in this repository are synthetic.

## Grain and keys

| Model object | Salesforce | HubSpot | Marketo |
| --- | --- | --- | --- |
| Account | Account | Company | Company or SFDC Account sync |
| Contact | Contact, converted Lead | Contact | Person / Lead |
| Opportunity | Opportunity | Deal | Opportunity sync |
| Contact membership | Opportunity Contact Role | Deal-contact association | Opportunity contact role via CRM |
| Touch | Campaign Member, plus Task or custom touch object | Marketing event, form submission, ad interaction | Activity log, form fill, program membership |
| Channel / source / medium | Campaign Type, Campaign Member status, UTM fields | Original source, latest source, UTM properties | Acquisition program, UTM, referrer |
| Campaign | Campaign | Campaign or UTM campaign | Program |
| Created date | Opportunity CreatedDate | Deal create date | Opportunity created date |
| Amount and stage | Amount, StageName | Amount, Deal stage | Opportunity amount and stage |

## Contact roles

Salesforce Opportunity Contact Role is the production membership table. Primary flag is useful for audit, and this model uses every role on the opportunity.

When roles are missing, the fallback uses every Contact on the Account. That fallback should be measured. A high fallback rate usually means Sales is creating opportunities without buying-committee hygiene.

HubSpot deal-contact associations play the same role. Marketo rarely owns opportunity membership, so the CRM association should win.

## Channel taxonomy

Keep the mapping table outside the CRM formula fields. Raw UTM values will not stay clean.

- Normalize source and medium before reporting
- Map to channel and sub-channel
- Flag unmapped values instead of forcing them into Organic or Direct
- Review unmapped volume every campaign cycle

## Touch log

A production touch log needs a stable person key, timestamp, channel, source, medium, campaign, and touch type.

Recommended Salesforce sources:

- Campaign Member for form, webinar, event, and list-driven responses
- Campaign Type mapped to the channel taxonomy
- Custom UTM fields on Lead and Contact for first web acquisition
- Task or activity for SDR meetings, kept distinct from marketing touches

Recommended HubSpot sources:

- Form submissions
- Marketing events
- Ad interactions
- Original source drill-down for web acquisition
- Sales email engagements, excluded from marketing credit unless the operating rule says otherwise

Recommended Marketo sources:

- Fill Out Form
- Interesting moments only when they represent a real response
- Program membership with success status
- Web activity only after bot and internal-traffic filters

## Lookback and last-touch cutoff

Store opportunity created timestamp, not just the date. Last touch in this model is the last qualifying touch before that timestamp. A demo request logged after the opportunity exists is a sales-cycle event, and it is not last-touch pipeline credit.

Lookback belongs in config. Ninety days is a common B2B starting point. Enterprise cycles may need 180. The dashboard should always print the lookback that produced the numbers.

## Exclusion rules

Direct and unknown traffic often inflate last touch because they sit closest to the form that Sales accepted. Sales emails inflate last touch because they happen after a human conversation starts. Both exclusions are configurable so the leadership team can see the before and after.

## Unattributed

Keep Unattributed visible. Hiding it makes every channel look more complete than the data. A rising Unattributed share is usually a tracking, campaign-member, or contact-role problem.

## Cutover checklist

1. Freeze the channel taxonomy and campaign naming convention
2. Backfill contact roles on open pipeline
3. Reconcile Campaign Member counts to the touch log
4. Run first-touch and last-touch on a closed quarter
5. Review the channel shift table with Demand Gen, Sales, and Finance
6. Only then publish sourced-pipeline targets
