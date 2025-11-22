# Bot Handler Contracts

**Feature**: 001-telegram-subscription-bot  
**Date**: 2025-11-22  
**Purpose**: Define input/output contracts for bot commands, callbacks, and state flows

## Overview

This directory contains contract specifications for all bot handlers. Each contract defines:
- **Trigger**: Command, callback_data pattern, or message type
- **Input**: Expected user input format
- **Preconditions**: Required user state or permissions
- **Output**: Bot response (text, media, keyboard)
- **Side Effects**: Database changes, external API calls, state transitions
- **Error Handling**: Error scenarios and fallback responses

## Handler Types

1. **Commands**: `/start`, `/admin`, `/partner`
2. **Callbacks**: Inline keyboard button clicks (callback queries)
3. **Messages**: Text input, payment confirmations
4. **Webhooks**: External payment provider notifications

## Files

- `user-commands.yaml`: User-facing commands and flows
- `payment-handlers.yaml`: Payment processing and webhooks
- `partner-handlers.yaml`: Partner program interactions
- `admin-handlers.yaml`: Admin panel operations
- `state-machines.yaml`: Multi-step conversation flows

## Notation

```yaml
handler_name:
  trigger: "Pattern that triggers this handler"
  preconditions: ["Required conditions"]
  input: "Expected input format"
  output: "Bot response"
  side_effects: ["Database/state changes"]
  errors: ["Error scenarios"]
```

