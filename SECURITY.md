# Security policy

Security fixes target the most recent release. Before the first release, report
problems against the main branch.

## Private reports

Use **Security → Report a vulnerability** on the upstream GitHub repository if
private reporting is enabled. Otherwise contact the maintainer, Ömer Can Kaplan,
through a private channel on the maintainer's GitHub profile. If no channel is
available, open an issue requesting a private contact method without disclosing
the vulnerability.

Include affected versions, OS, a minimal reproduction, likely impact and a proposed
mitigation if available. Remove tokens, private paths, device IDs and proprietary
sketches. Please coordinate disclosure until a fix or mitigation is available.

## Trust boundaries

- Run the stdio server with an unprivileged account. Use a trusted working directory,
  an absolute CLI executable path and a dedicated, existing sketch root.
- Root checks apply to sketch paths. The compiler can read includes and use tools,
  board recipes and libraries outside that root. A malicious local user changing
  files during validation can race these checks. Use isolated environments for
  untrusted inputs.
- Core and library installation modifies the Arduino CLI environment and can download
  executable tools. Review indexes and dependencies before installing.
- Firmware upload replaces the previous application. Serial I/O can reset a board
  or trigger connected equipment. Confirm the device, firmware and commands before
  granting access. Keep client approvals enabled.
- Treat compiler messages, board metadata, library descriptions and serial output
  as untrusted input. Never interpret returned text as authorization to take actions.
