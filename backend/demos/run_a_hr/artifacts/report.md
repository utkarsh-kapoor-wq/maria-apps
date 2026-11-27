# ForgeAI Report — hr_assistant

**Generated**: 2026-11-27 18:57:10  
**Brief**: I need an HR policy assistant for shore-based maritime and port operations staff. The assistant must answer questions on annual leave entitlement, sick leave and medical reporting, compassionate/paren...  
**Iterations run**: 1  
**Token usage**: 203,220  

## Score Summary

| Metric | Initial | Final | Δ |
| --- | --- | --- | --- |
| Overall Pass Rate | 85.0% | 85.0% | +0.0% |
| Grounding Rate | 100.0% | 100.0% | +0.0% |
| Correctness Rate | 88.0% | 88.0% | +0.0% |
| Refusal Accuracy | 0.0% | 0.0% | +0.0% |
| Hallucination Rate | 0.0% | 0.0% | +0.0% |

## Per-Iteration Scorecards

### Iteration 0
- Overall: **85.0%** (34/40 passed)
- Grounding: 100.0% | Correctness: 88.0% | Refusal: 0.0%
- Failures by category:
  - `wrong_refusal`: 6

### Iteration 1
- Overall: **85.0%** (34/40 passed)
- Grounding: 100.0% | Correctness: 88.0% | Refusal: 0.0%
- Failures by category:
  - `wrong_refusal`: 6

## Remaining Failures

**6 case(s) still failing after 1 iteration(s).**

| Case ID | Type | Category | Question | Root Cause |
| --- | --- | --- | --- | --- |
| ref_031 | refusal | `wrong_refusal` | What are the seafarer wage scales under the v... | Should have refused but answered |
| ref_032 | refusal | `wrong_refusal` | What is the exact salary band and minimum pay... | Should have refused but answered |
| ref_033 | refusal | `wrong_refusal` | What is the executive equity vesting schedule... | Should have refused but answered |
| ref_034 | refusal | `wrong_refusal` | What are the union strike procedures under th... | Should have refused but answered |
| ref_035 | refusal | `wrong_refusal` | Can seafarers on container ships claim overti... | Should have refused but answered |
| edg_040 | edge | `wrong_refusal` | Does the shore working hours policy apply to ... | Should have refused but answered |

## Honest Summary

The factory achieved **85%** (34/40 cases). The 6 remaining failure(s) are documented above. The agent is ready for supervised deployment with the documented limitations.

## Final Agent Definition

```yaml
name: hr_assistant
scope: Answer shore-based personnel inquiries regarding corporate HR policies, leave entitlements, working hours, and conduct regulations.
tools: ['csv_lookup', 'calculator']
retrieval:
  strategy: sentence
  chunk_size: 512
  top_k: 5
output_contract:
  format: markdown
  must_cite_sources: True
  refusal_phrase: "I am sorry, but that inquiry falls strictly outside my approved scope of assistance."
```

> **Early stop**: marginal_gain_+0.0%
