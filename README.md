# SS4H Zigbee Regnmåler for Home Assistant

HACS-integrasjon for [SS4H-ZRG Zigbee Rain Gauge](https://smartsolutions4home.com/ss4h-zrg-zigbee-rain-gauge/), en DIY-regnmåler med vippeskål og en Zigbee-dørsensor fra Aqara. Integrasjonen gjør veltingene om til millimeter nedbør. Du skriver inn din egen målte kalibreringsverdi, så du ikke er låst til en fast verdi.

> Dette er et uavhengig prosjekt. Det er ikke laget av eller tilknyttet SmartSolutions4Home. Designet av måleren er deres, og du finner det via lenken over.

## Hva du får

| Sensor | Enhet | Beskrivelse |
|---|---|---|
| Nedbør totalt | mm | Summen siden integrasjonen ble satt opp. Egnet for statistikk. |
| Nedbør i dag | mm | Nullstilles ved midnatt (lokal tid). |
| Nedbør siste time | mm | Nedbør de siste 60 minuttene. |
| Veltinger totalt | antall | Rå teller, nyttig ved kalibrering og feilsøking. |

## Forutsetninger

- Home Assistant 2026.10 eller nyere.
- En SS4H-ZRG-måler der veltesensoren er en Zigbee-dørsensor lagt til i Home Assistant, via ZHA eller Zigbee2MQTT.
- Sensoren må skifte mellom `på` og `av` ved hver veltning. Det gjør den når magneten flytter seg fra den ene siden av sensoren til den andre.

## Installasjon

Integrasjonen er med i HACS sin standardliste, så du finner den direkte der.

1. Søk etter **SS4H Zigbee Rain Gauge** og installer den. I Home Assistant 2026.11 og nyere ligger dette under **Innstillinger → Marketplace**. I tidligere versjoner bruker du **HACS**.
2. Start Home Assistant på nytt.

Finner du den ikke ennå? Det kan ta en stund etter at den er godkjent i standardlisten. Da kan du legge den til manuelt: i HACS (Home Assistant 2026.10 og eldre) trykker du på menyen med tre prikker øverst til høyre og velger **Custom repositories**. Lim inn `https://github.com/ahottesen/ha-ss4h-zrg`, velg kategorien **Integration**, og trykk **Add**. Installer deretter som vanlig.

## Oppsett

1. Gå til **Innstillinger → Enheter og tjenester → Legg til integrasjon** og søk etter **SS4H Zigbee Rain Gauge**.
2. Velg veltesensoren. Med en Aqara-sensor i ZHA er den ofte `binary_sensor.lumi_lumi_sensor_magnet_aq2_opening`.
3. Skriv inn **målt volum per veltning** (ml) fra kalibreringen. Standardverdien er 5,0 ml.
4. Skriv inn **trakt-radius** (mm). Standardverdien er 55 mm for SS4H-ZRG.

Sensorenes entity-ID-er får navn etter språket i Home Assistant. Med norsk språk blir de for eksempel `sensor.ss4h_regnmaler_nedbor_i_dag`. Sjekk de faktiske navnene under **Innstillinger → Enheter og tjenester**.

## Kalibrering

Hell vann i vippeskålen til den velter, og noter volumet. Det tallet skriver du inn som **målt volum per veltning**. Hvis måleren velter ved 4,9 ml, skriver du inn `4,9`.

Integrasjonen regner volumet om til nedbør med formelen

    mm per veltning = volum (ml) × 1000 / (π × r²)

der `r` er innvendig radius på trakten. For SS4H-ZRG (r = 55 mm) blir det:

| Målt volum per veltning | Nedbør per veltning |
|---|---|
| 5,0 ml (standard) | 0,5261 mm |
| 4,9 ml | 0,5156 mm |

Gjør gjerne flere målinger og bruk gjennomsnittet.

Du kan endre kalibreringen når som helst under **Innstillinger → Enheter og tjenester → SS4H Zigbee Rain Gauge → Konfigurer**. Ny verdi gjelder fra og med neste veltning. Nedbør som allerede er registrert, beholdes.

## Eksempel på dashbord

```yaml
type: entities
title: Regnmåler
entities:
  - entity: sensor.ss4h_regnmaler_nedbor_i_dag
  - entity: sensor.ss4h_regnmaler_nedbor_siste_time
  - entity: sensor.ss4h_regnmaler_nedbor_totalt
```

## Begrensninger

- Veltinger som skjer mens Home Assistant er avslått, eller mens veltesensoren er `unavailable`, telles ikke.
- Nedbør fra før integrasjonen ble satt opp er ikke med i totalene.
- Ved krasj eller strømbrudd kan veltinger de siste 30 sekundene gå tapt, fordi lagringen er litt forsinket.
- Mengdene er et anslag. Nøyaktigheten avhenger av kalibreringen og av at vippeskålen fungerer slik den skal.

## Slik fungerer det

Integrasjonen lytter på tilstandsendringene til veltesensoren. Hver endring mellom `på` og `av` telles som én velt. Totalen og dagsverdien lagres i Home Assistant og gjenopprettes etter omstart. Fjerner du integrasjonen, slettes de lagrede verdiene.

## Utvikling

Testene kjører mot Home Assistants egen testharness:

```bash
python3.14 -m venv .venv
source .venv/bin/activate
pip install -r requirements_test.txt
pytest
```

## Lisens og kreditering

- Kode: [MIT](LICENSE).
- Regnmåleren SS4H-ZRG er designet av [SmartSolutions4Home](https://smartsolutions4home.com/ss4h-zrg-zigbee-rain-gauge/). Kalibreringsmetoden og trakt-radiusen på 55 mm er hentet fra deres beskrivelse.
