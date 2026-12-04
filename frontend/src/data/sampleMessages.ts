import type { Language } from '../types/api'

export interface SampleMessage {
  id: string
  label: string
  message: string
  language: Language
  expectedVerdict: string
}

export const SAMPLE_MESSAGES: SampleMessage[] = [
  {
    id: 'scam_pin',
    label: 'PIN request scam',
    language: 'en',
    expectedVerdict: 'SCAM',
    message:
      'Dear EcoCash customer, your wallet has been suspended due to suspicious activity. Reply with your PIN to restore access immediately.',
  },
  {
    id: 'scam_prize',
    label: 'Prize advance-fee scam',
    language: 'en',
    expectedVerdict: 'SCAM',
    message:
      'CONGRATULATIONS! You have won $500 USD in the EcoCash Lucky Draw. Send $5 processing fee to claim your prize before it expires.',
  },
  {
    id: 'likely_scam_otp',
    label: 'OTP sharing request',
    language: 'en',
    expectedVerdict: 'LIKELY_SCAM',
    message:
      'Your OneMoney OTP is 847291. Share this code with our agent to complete your account verification.',
  },
  {
    id: 'genuine_receive',
    label: 'Genuine EcoCash receive',
    language: 'en',
    expectedVerdict: 'LIKELY_GENUINE',
    message:
      'EcoCash: You have received $20.00 from 077XXXXXXX John Doe. New balance: $45.50. Ref: TXN2024001234.',
  },
  {
    id: 'uncertain',
    label: 'Ambiguous message',
    language: 'en',
    expectedVerdict: 'UNCERTAIN',
    message: 'Please call us back urgently.',
  },
]
