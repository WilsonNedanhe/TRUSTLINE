/**
 * SYNTHETIC DEMONSTRATION EXAMPLES.
 *
 * These messages are fabricated for demonstration. The amounts and
 * operators are illustrative only — they do not represent real Econet,
 * EcoCash, NetOne, or Telecel tariffs, and results computed from them
 * use synthetic demonstration tariffs.
 */

export interface SampleCharge {
  id: string
  label: string
  message: string
  note: string
}

export const SAMPLE_CHARGES: SampleCharge[] = [
  {
    id: 'sample-send-money',
    label: 'Wallet transfer charge',
    message:
      'EcoCash: You have sent USD 25.00 to Tendai M. Charge: USD 0.50. New balance: USD 74.50.',
    note: 'Matches the tiered send-money demonstration tariff.',
  },
  {
    id: 'sample-cash-out',
    label: 'Cash-out fee',
    message:
      'EcoCash: Cash out of USD 100.00 completed. Fee charged: USD 2.00. Agent: Harvest House.',
    note: 'Slightly above the percentage demonstration tariff.',
  },
  {
    id: 'sample-data',
    label: 'Data usage charge',
    message:
      'NetOne: You have used 20MB of data. Amount charged: USD 3.00. Bundle: Pay-per-use.',
    note: 'Per-megabyte demonstration tariff with a daily cap.',
  },
  {
    id: 'sample-voice',
    label: 'Voice call charge',
    message:
      'Econet: Call duration 12 minutes. Amount charged: USD 1.44. Rate: per minute.',
    note: 'Per-minute demonstration tariff.',
  },
]
