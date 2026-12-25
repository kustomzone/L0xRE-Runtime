# L0xRE-NEXT v0.2.3 release notes

[Download](https://github.com/seanyourhighness/L0xRE-Runtime/releases/tag/l0xre-v0.2.3) · [v0.2.2 release notes](V022-RELEASE.md) · [Installer](../install/README.md)

A bug-fix update for servers with several users (`-np 2` and more). Models, profiles and settings are the same as in v0.2.2: replace the old folder with the new one.

**Update if you run v0.2.2 with Muse Glimmer 1.5.** With one user the update is recommended, with several it is needed.

### Fixed

- **Crash with two or more users on Glimmer** (`glimmer-low`, `glimmer-mid`, v0.2.2 only). The server could stop with `CUDA error: an illegal memory access was encountered` once the users together held more than 8,192 tokens. The kernel that scores pages read past the end of the page table. With one user it could also read a few entries too far just before every multiple of 8,192 tokens. We saw no crash there, but the read was wrong and is gone.
- **Crash with eight users and no draft model** (v0.2.1 and v0.2.2). The server stopped with `stack smashing detected` on the first prompts, because one step had more small inputs than a buffer holds.

If you have to stay on v0.2.2 with several Glimmer users, set `L0XRE_GLIMMER_QSA_VERIFY=7` in the profile's `env`.

### Several users on an RTX 3060

`glimmer-low`, total tokens per second over all users. Each user has a history of their own.

| Slots | Settings | Histories of 12,500 tokens | Histories of 40,000 tokens | Peak MiB |
|---:|---|---:|---:|---:|
| 1 | standard | 64 | – | 11,365 |
| 2 | standard | 80 to 85 | 83 | 11,475 |
| 4 | `--low-vram on` | **103** | 97 | **11,323** |

- Start four slots with `python3 launch.py --profile glimmer-low --low-vram on -- -np 4`. Do not use four slots with the standard settings on a 12 GB card, they need more memory than our limit of 11,488 MiB.
- A single user on a server with several slots is as fast as before. With four busy users each one gets about 25 t/s.
- Slots do not share a prompt on Glimmer. When four long prompts arrive together they are read one after the other.

### Choose your download

Use `.zip` for native Windows or `.tar.zst` for Linux and WSL2. Choose **SM86** for RTX 30, **SM89** for RTX 40, and **SM120** for RTX 50. The archives are self-contained: no CUDA Toolkit is needed. Verify downloads with `SHA256SUMS`.

Start with `python3 launch.py --profile glimmer-low` on Linux or `py -3 launch.py --profile glimmer-low` on Windows, then open **http://127.0.0.1:8080/**. There are no new model files. Coming from v0.2.1, Glimmer downloads two files (1.85 GB) at the first start, see the [v0.2.2 notes](https://github.com/seanyourhighness/L0xRE-Runtime/releases/tag/l0xre-v0.2.2).

### Checked

- Two new tests, one for each bug. Both fail on the old code and pass on the fixed code.
- Long private histories of 15,000 tokens on the RTX 4090: 4 users 32 of 32 answers right, 2 users 16 of 16, nothing leaked between them. 4 users with 40,000 tokens each run on the RTX 3060 and the RTX 4090.
- L0xRE tests: all pass on the RTX 3060 and the RTX 4090. One needs a model file and was skipped.
- With our settings off, output is identical to upstream llama.cpp on two stock models (RTX 4090).
- One user is as fast as in v0.2.2: within 1.2% on the RTX 4090 and 0.5% on the RTX 3060.
- Images and text on the packed Linux archives: every RTX 40 profile passes on the RTX 4090, and all 11 checks pass on the RTX 3060, within their memory limits. Launcher tests pass on Linux and Windows.

### Known limits

- **RTX 50 archives were not run on a GPU for this release**, because our RTX 5090 was busy. They are built from the same code as the RTX 30 and RTX 40 archives, and both fixes are the same on every card. v0.2.2 was fully tested on the RTX 5090. If something is wrong there, go back to v0.2.2 and open an issue.
- **12 GB RTX 40 and RTX 50 cards** were not available for tests. They start with the small batch and page cache.
- **RTX 3060, standard setting:** 11,481 MiB at a 253,000-token prompt with one user, just inside our limit of 11,488. For longer prompts, several users, or other programs on the card, use the low-memory setting.
- **`qwen38-mid` on 16 GB cards** still exceeds our own memory limit by 84 MiB after a 20,000-token prompt, as in v0.2.1 and v0.2.2.
- **Windows:** the three archives passed the checksum check, and the launcher tests ran on the RTX 50 archive. None was run on a GPU for this release. v0.2.2 was tested on Windows with an RTX 5090.
- **Inkling** still serves one user at a time in its long-context mode.

Speeds with one user are those of [v0.2.2](https://github.com/seanyourhighness/L0xRE-Runtime/releases/tag/l0xre-v0.2.2).

### SHA-256 checksums

| File | Size (bytes) | SHA-256 |
|---|---:|---|
| `L0xRE-v0.2.3-linux-sm120.tar.zst` | 472,749,318 | `19b88505a09b2e5ea3980017dfad5bc116325de4ee33f75e07f0663cdc03b60d` |
| `L0xRE-v0.2.3-linux-sm89.tar.zst` | 468,542,662 | `9d011cc8e624937aa319d4c723724802994f31d6452ce9acd5e70684f5ef7b75` |
| `L0xRE-v0.2.3-linux-sm86.tar.zst` | 469,157,193 | `c3bad177479811778118a042ad9e0c887d4447fc80b147f11f662f1608a14900` |
| `L0xRE-v0.2.3-windows-sm120.zip` | 473,550,613 | `fbba5575e7b001d76a5a0a7b47027c957ef59af6f9273367832cc6f65084a975` |
| `L0xRE-v0.2.3-windows-sm89.zip` | 436,548,806 | `6673ac8ada9b9becdf89194684a5eda326fc66d6fca50ed67592ffe35b8f8dad` |
| `L0xRE-v0.2.3-windows-sm86.zip` | 436,362,309 | `1dfa9bda169672818cd77ea35ab3bfceda5cb03c4c04f4b8be414dc1a1cc660e` |

Built from `4ad5230a9a75` with the clean-room `l0xre-kv` library at `bb77b2c3160f` and CUDA 13.3.

