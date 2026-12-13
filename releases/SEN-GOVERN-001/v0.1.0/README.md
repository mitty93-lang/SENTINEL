# TabletopClear v0.1.0

## About

TabletopClear checks the governance packet for a labeled, fictional security tabletop before the session starts. Training planners can use it to confirm that someone owns the stop decision, roles are separate, and each participant has recorded consent for the exercise window. It reads a supplied local plan and never runs an exercise, contacts participants or captures activity.

**SEN-CY-16-03: Exercise governance**  
Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.

## Quick start

With Python 3.10 or newer, run this from the extracted ZIP:

```sh
python tool.py example.json
```

The fictional example passes. Exit 0 means the packet meets these declared readiness rules. Exit 1 means it has unresolved governance findings, and 2 means invalid input or file error. The report includes only aggregate counts, the exercise ID, control findings and the packet's SHA-256; it does not echo participant IDs.

## Packet rules

- Supply the start and end for a session of 24 hours or less, with whole seconds and an explicit UTC offset.
- Supply three different roster IDs for facilitator, observer and stop owner. Use opaque identifiers.
- Declare that the fictional nature is explicit, a stop action is available, and no real system or external contact is involved. This profile allows 0 to 30 days of retention.
- For every roster member, enter consent before the start and an expiration at or after the end. A pending or declined decision blocks readiness. Pending records have two null dates. Declined records have a record date but no expiration date.
- The application checks the declared governance metadata. Maintain the underlying voluntary records through your own trusted process; it does not authenticate consent or enforce deletion.

Reports are local JSON; fixture and license information are included. See the [CISA tabletop exercise resource](https://www.cisa.gov/resources-tools/services/cisa-tabletop-exercise-packages) for broader planning guidance. Run `python -m unittest -q` to verify the included examples and error paths.
