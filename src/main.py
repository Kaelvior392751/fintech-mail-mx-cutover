from infra_mail import InfraiClient, MailCutover, MxRecord, publish_cutover


def main() -> None:
    cutover = MailCutover(
        domain="payments.example.com",
        records=(
            MxRecord("@", "mx-primary.example.net", priority=10),
            MxRecord("@", "mx-secondary.example.net", priority=20),
        ),
    )
    result = publish_cutover(InfraiClient(), cutover)
    print(f"MX cutover prepared for {result['domain']} in zone {result['zone_id']}")
    print(f"Configured outbound domains: {len(result['email_domains'])}")


if __name__ == "__main__":
    main()
