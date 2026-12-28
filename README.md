# Hermes R1 releases

Everything a Rabbit R1 with the Hermes ION1 firmware needs from outside: signed builds of its app, and the Hermes plugin that connects it.

## Connect an R1 to your Hermes

You need Hermes 1.1.1 or newer with the Webapp open at a public HTTPS address, such as a [Cloudflare Tunnel](https://hermesagent.com/docs/user-guide/features/webapp-auth#example-cloudflare-tunnel). The R1 connects to that address from any network. It cannot pass an extra login page in front of Hermes, such as Cloudflare Access.

1. On the computer that runs Hermes, install the plugin and restart the gateway:

   ```sh
   hermes plugins install MaksimKravchuk/hermes-r1-releases/hermes-r1 --enable
   hermes gateway restart
   ```

2. Open Hermes in a browser at its public address. In **Hermes Market → Installed**, turn on **Rabbit R1**. Then open **Rabbit R1** in the sidebar.
3. On the R1, press **Connect**, scan the QR code and confirm the address.

A code works once and for two minutes. The page replaces it by itself. A connected R1 acts as you in Hermes. **Disconnect** on the same page ends its access at once. An R1 that stays offline for 30 days has to scan again.

`hermes plugins update hermes-r1` installs a newer version of the plugin.

## App builds

The R1 checks `update.json` once a day and installs a newer version by itself.

The current firmware uses the public LineageOS test key, so the APK signature alone does not prove where a build came from. `update.json` lists the SHA-256 of the latest APK.
