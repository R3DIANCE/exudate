# exudate.kit

The parts of [exudate](https://github.com/R3DIANCE/exudate) that need no server and no access to the computer: input rules on your types, signed and encrypted values, tokens, passwords, API keys, webhooks, uploads, caches, limits, job queues, events, translations and feature flags.

```sh
blood pkg add github:R3DIANCE/exudate@v0.4.0 --path kit --name exudate.kit
```

```blood
@derive(std.Json, exudate.kit.Valid)
struct SignUp {
    @exudate.kit.Valid(format: .Email, max: 200)
    email: str,
    @exudate.kit.Valid(min: 12, max: 200)
    password: str,
}

fn main() needs { std.sys.Stdio } fails { std.json.Bad, std.sys.IoError, exudate.kit.WeakSecret } {
    let form = std.json.decode<SignUp>("{\"email\":\"ada@example\",\"password\":\"short\"}")?
    for issue in exudate.kit.issues(form) { std.sys.Stdio.write_out("${issue.path}: ${issue.message}\n")? }

    let signer = exudate.kit.Signer.new("invite", ["a secret of at least 32 characters"])?
    let link = signer.sign_until("team-7", 2_000)
    std.sys.Stdio.write_out("${signer.open_at(link, 1_999)} ${signer.open_at(link, 2_000)}\n")?
}
```

| Part | What it does |
| --- | --- |
| `Valid`, `issues`, `require_valid` | Rules written on the fields of a type. Returns every broken rule with its path |
| `Signer`, `Sealer` | Signed values with an end, and encrypted ones. Secrets can be changed without signing everybody out |
| `Json` | A JSON document of any shape that you can read and change, as input or output of a route. A quarter of the time of `std.json.Value` |
| `TokenKey`, `read_token` | JSON Web Tokens with HS256 or Ed25519. The key decides the algorithm, never the token |
| `hash_password`, `check_password`, `ApiKeys` | Argon2id, and API keys of which only a hash is kept |
| `Access`, `covers` | Roles that include others, permissions with wildcards |
| `OAuthLogin` | Sign-in with OAuth 2: state, PKCE, and reading the answer. You send the token request |
| `webhook_signed`, `stripe_signed`, `github_signed`, `slack_signed`, `SeenIds` | Checks webhooks, and drops the ones seen before. `sign_webhook` signs your own |
| `Cache`, `Limiter`, `Networks` | A bounded cache (SIEVE), rates per name (GCRA), lists of networks |
| `Breaker`, `Bulkhead` | Stops calls to a service that is down, and limits calls at the same time |
| `JobQueue`, `Feed`, `Topics` | Jobs with retries and priorities, events for many readers, members of rooms. All bounded, all in memory |
| `parse_upload`, `check_files`, `file_kind` | Multipart forms without copying, and what a file really is |
| `Messages`, `Flags` | Translations with plural forms, and features for a share of the users |
| `etag`, `preferred`, `escape_html` | ETags, choosing from `Accept` headers, text for HTML |

You pass in the time and random bytes yourself, so everything can be tested without waiting.

## Limits

- Signing, tokens, passwords and encryption use Blood's `std.crypto`. It has **not been audited**, and Blood calls it early. Do not protect anything valuable with it yet.
- Tokens: no RS256 or ES256, because `std.crypto` has neither RSA nor P-256. So keys of big identity providers (JWKS) do not work.
- `escape_html` is for text and quoted attributes, not for scripts, styles or URLs that strangers chose.
- Lengths of text count bytes.

MIT licence.
