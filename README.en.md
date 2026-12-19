# Apple Contacts cleanup

Safely bulk-clean iCloud contacts from a Mac: name casing, international phone formats (FR, CH, BE), organisation names and phone labels. Includes a backup, a local preview, a one-card test, a journal and a check against what iCloud.com really holds. It never creates, deletes or merges cards, and never reads notes.

Works as an agent skill for Claude Code and Codex, or by hand with the scripts. The instructions in [SKILL.md](skill/harmonisation-contacts-apple/SKILL.md) are in French.

> Provided as is, without support. Issues are closed; users may help each other in Discussions. Never post contact data there.

## Lessons learned

- **Silent permission denial.** A terminal or agent may be refused Contacts access without any prompt. A small local app fixes this.
- **Error 134092.** Cards with a note cannot be saved by apps lacking Apple's notes entitlement. Script the Contacts app instead.
- **Edits that never sync.** Changes made in quick succession can stay on the Mac forever, with no error. Work in batches of 6 with pauses; to resend a card, add and immediately remove a trailing space in the name.
- **Trust only the server.** Export from iCloud.com and compare.

Tested on one Mac and one address book, and generalised since. Make a full archive first (Contacts > File > Export > Contacts Archive). Not affiliated with Apple, Anthropic or OpenAI. MIT licence, no warranty.
