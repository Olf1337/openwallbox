// The "Wallbox" page. In the look "Relief" of Proxon Control's page, for wallboxes.
// Everything is read live from Home Assistant: the wallboxes are the devices of this integration's config entries.

const TEXT = {
  de: {
    home: "Wallboxen", history: "Verlauf", settings: "Einstellungen", menu: "Menü", updated: "OpenWallbox wurde aktualisiert. Lade die Seite neu, um die neue Version zu sehen.", reload: "Neu laden",
    ok: "Alles in Ordnung",
    reach: (n, all) => all === 1 ? "Wallbox erreichbar" : `${n} von ${all} Wallboxen erreichbar`,
    offline: "nicht erreichbar", offlineLong: "Die Wallbox antwortet nicht. Prüfe Strom und WLAN.", newAddress: "Neue IP-Adresse? Trag sie unter ⋮ → „Neu konfigurieren“ ein.",
    charging: "lädt", ready: "bereit", idle: "lädt nicht",
    max: "max.", peakShort: "Höchstwert", maxCurrent: "Max. Ladestrom", phase3: "3-phasig", phase1: "1-phasig", dip: "Eingestellt über die DIP-Schalter in der Wallbox.",
    box: "Wallbox",
    charge: "Laden", soc: "Ladestand", session: "Geladen", power: "Ladeleistung",
    link: "Ladeleistung anzeigen", linkText: "OpenWallbox kann von der Wallbox keine Live-Ladewerte lesen. Verknüpfe Sensoren, z. B. von EVCC.", total: "Insgesamt geladen",
    wifi: "WLAN", eebus: "Energiemanager", firmware: "Firmware", cellular: "Mobilfunk", lan: "LAN", conn: "Verbindungen", network: "Netzwerk", hostname: "Hostname", mac_address: "MAC-Adresse", brand: "Hersteller", model: "Modell", apn: "Zugangspunkt (APN)", rssi: "Signal", state: "Status", connected: "Verbunden", paired: "Gekoppelt", name: "Name",
    address: "Adresse in Home Assistant", netOpen: "Weboberfläche der Wallbox öffnen",
    ipv4_mode: "IP-Adresse beziehen", ip_address: "IP-Adresse", subnet_mask: "Subnetzmaske", gateway: "Gateway", dns_server: "DNS-Server", ipAuto: "Automatisch (DHCP)", ipFixed: "Fest eingestellt",
    none: "Noch keine Wallbox eingerichtet", noneText: "Füge deine erste Wallbox mit IP-Adresse und Konfigurationspasswort hinzu.",
    add: "Wallbox hinzufügen", current: "Strom an den Messspulen", peak: "Höchstwert je Zeitabschnitt, in Ampere.",
    h6: "6 h", h24: "24 h", d7: "7 Tage", loading: "Lädt …", noData: "Für diesen Zeitraum gibt es keine Werte.", noHist: "Der Verlauf konnte nicht geladen werden.",
    look: "Darstellung", lookFoot: "Gilt für deinen Benutzer auf allen Geräten.", color: "Farbe",
    green: "Grün", blue: "Blau", amber: "Bernstein", rose: "Rosé",
    language: "Sprache", unit: "Temperatureinheit", reboot: "Neustart", rebootSub: "Die Wallbox ist danach kurz nicht erreichbar.",
    rebootDo: "Neu starten", rebootSure: "Wirklich?", rebooted: "Neustart gesendet", device: "Gerät öffnen", configure: "Konfigurieren",
    commboard: "Com-Board", powerboard: "Power-Board", failed: "Das hat nicht geklappt", diag: "Diagnose", diagSub: "Für Fehlermeldungen. Ohne Passwort, Adressen und Seriennummern.", diagDo: "Herunterladen", diagOffline: "Diagnose herunterladen", boxes: "Weitere Wallbox",
    values: "Ladewerte", valuesChange: "Ladewerte verknüpfen", valuesNone: "Nicht verknüpft", valuesDo: "Verknüpfen", save: "Speichern", saving: "Wird gespeichert …", saved: "Gespeichert",
    evccNow: "jetzt", otherSensors: "Weitere Sensoren", nothing: "Nicht anzeigen", now: v => `Aktuell: ${v}`,
    valuesHint: { charge_power: "Sensor in W oder kW.", vehicle_soc: "Sensor in %, vom Auto oder von EVCC.", session_energy: "Energie des aktuellen Ladevorgangs in kWh.", total_energy: "Zähler in kWh, der immer weiter läuft.",
      charge_current: "Sensor in A. EVCC meldet hier den vorgegebenen Strom.", current_l1: "Gemessener Strom in A.", current_l2: "Gemessener Strom in A.", current_l3: "Gemessener Strom in A.", active_phases: "Sensor mit 1, 2 oder 3.",
      vehicle: "Auswahl oder Sensor mit dem Namen.", vehicle_connected: "Sensor, der Ein meldet, wenn ein Auto angesteckt ist.", charge_mode: "Auswahl, z. B. Aus, Smart, Sofort. Lässt sich auf der Seite umschalten." },
    valueNames: { total_energy: "Insgesamt geladen", charge_current: "Ladestrom", current_l1: "Strom L1", current_l2: "Strom L2", current_l3: "Strom L3", active_phases: "Phasen", vehicle: "Fahrzeug", vehicle_connected: "Fahrzeug angeschlossen", charge_mode: "Lademodus" },
    groups: { charge: "Laden", current: "Strom und Phasen", car: "Fahrzeug und Lademodus" }, linkedOf: (n, all) => n ? `${n} von ${all} gewählt` : "Nichts gewählt", linkedAll: n => n === 1 ? "1 Wert verknüpft" : `${n} Werte verknüpft`,
    twin: name => `Die Ladeleistung ist auch mit „${name}“ verknüpft, beide zeigen deshalb dieselben Werte. Wähle für eine der beiden einen anderen Ladepunkt oder löse die Verknüpfung.`, taken: name => `schon mit ${name} verknüpft`,
    misfitIs: (name, value) => `Verknüpft ist „${name}“ (${value}).`, misfitAny: name => `Der verknüpfte Sensor passt nicht: ${name}.`, currents: "Strom je Phase", phasesOf: n => `${n}-phasig`, plugged: "angeschlossen", unplugged: "nicht angeschlossen", noCar: "Kein Fahrzeug", guest: "Gastfahrzeug", since: x => `Seit ${x} Uhr`, socUnknown: "Ladestand unbekannt",
    modes: { off: "Aus", smart: "Smart", pv: "PV", minpv: "Min+PV", now: "Sofort" },
    sources: {
      evcc_intg: { take: "Ladepunkt aus EVCC übernehmen", list: "Von EVCC", from: n => `Aus EVCC: ${n}`, not: "Nicht aus EVCC", notText: "Diese Werte liefert EVCC gerade nicht, oder du hast einen eigenen Sensor gewählt." },
      elli_cloud: { take: "Wallbox aus der Elli-Cloud übernehmen", list: "Aus der Elli-Cloud", from: n => `Aus der Elli-Cloud: ${n}`, not: "Nicht aus der Elli-Cloud", notText: "Diese Werte liefert die Elli-Cloud gerade nicht, oder du hast einen eigenen Sensor gewählt. Den Ladestand bekommst du zum Beispiel aus der Integration deines Autos.", hint: "Die Werte kommen über das Internet, beim Laden etwa alle 2 Minuten." },
    },
    free: "Einzeln anpassen", freePick: "Sensoren einzeln wählen",
    yes: "Ja", no: "Nein", unlink: "Verknüpfung lösen", unlinkAsk: "Diese Wallbox zeigt dann keine Ladewerte mehr. An den Sensoren selbst ändert sich nichts.",
    evccOff: "EVCC hat die Sensoren für den Strom je Phase, sie sind dort aber ausgeschaltet.", evccOn: "Einschalten", evccWait: "Eingeschaltet. Nach dem Speichern dauert es etwa eine Minute, bis Werte kommen.",
    misfit: { charge_power: "Der verknüpfte Sensor misst keine Leistung.", vehicle_soc: "Der verknüpfte Sensor liefert keinen Ladestand in %.", session_energy: "Der verknüpfte Sensor misst keine Energie." },
    counter: "Das ist ein Gesamtzähler. Er zeigt alles, was je geladen wurde, nicht den aktuellen Ladevorgang.",
    change: "Ändern", manage: "Verwalten", close: "Schließen", cancel: "Abbrechen", back: "Zurück", next: "Weiter", done: "Fertig", retry: "Erneut versuchen",
    wifiChange: "WLAN ändern", eebusChange: "Energiemanager verwalten",
    scanning: "Die Wallbox sucht nach Netzwerken …", rescan: "Erneut suchen", other: "Anderes Netzwerk …", ssid: "Name des Netzwerks", wifiPassword: "WLAN-Passwort", passwordHint: "Das Netzwerk muss mit WPA2 verschlüsselt sein. Das Passwort geht nur an die Wallbox.", show: "Anzeigen", hide: "Verbergen",
    dhcp: "Automatisch", static: "Feste Adresse", staticHint: "Nimm eine Adresse, die dein Router nicht an andere Geräte vergibt.",
    wifiAsk: n => `Die Wallbox verlässt ihr aktuelles WLAN und verbindet sich mit „${n}“. Klappt das nicht, ist sie womöglich nur noch per LAN-Kabel oder über ihren Hotspot erreichbar.`, wifiDo: "Jetzt verbinden",
    wifiBusy: n => `Die Wallbox verbindet sich mit „${n}“. Das dauert bis zu einer Minute. Schalte sie jetzt nicht aus.`,
    out: {
      connected: n => `Die Wallbox ist mit „${n}“ verbunden.`, moved: (n, h) => `Die Wallbox ist mit „${n}“ verbunden. Home Assistant nutzt jetzt ihre neue Adresse ${h}.`,
      not_connected: n => `Die Wallbox antwortet, ist aber nicht mit „${n}“ verbunden. Prüfe das Passwort und versuche es noch einmal.`,
      unconfirmed: (n, h) => `Die Wallbox hat die neuen Einstellungen, antwortet aber nicht unter ${h}. Hat sie eine neue IP-Adresse bekommen, sieh im Router nach und trag sie unter Einstellungen → Geräte & Dienste → OpenWallbox → ⋮ → „Neu konfigurieren“ ein. Steht sie auch dort nicht, verbinde sie per LAN-Kabel oder über ihren Hotspot und prüfe das WLAN-Passwort.`,
    },
    err: {
      invalid_ssid: "Gib den Namen des Netzwerks ein, höchstens 32 Zeichen.", invalid_password: "Ein WLAN-Passwort hat 8 bis 64 Zeichen.", invalid_ip: "Das ist keine gültige IP-Adresse.", invalid_mask: "Das ist keine gültige Subnetzmaske, zum Beispiel 255.255.255.0.",
      invalid_gateway: "Das Gateway muss eine andere Adresse im selben Netzwerk sein.", address_in_use: "Diese Adresse nutzt schon eine andere eingerichtete Wallbox.",
      offline: "Die Wallbox antwortet gerade nicht.", refused: "Die Wallbox hat das abgelehnt. Es wurde nichts geändert.", busy: "Die Wallbox ändert gerade schon ihre Netzwerkeinstellungen.", no_cable: "An der Wallbox steckt gerade kein LAN-Kabel.", cellular_refused: "Die Wallbox hat das abgelehnt. Womöglich hat der Anbieter den Mobilfunk gesperrt, dann hilft nur sein Kundendienst.", short_password: "Das Passwort muss 8 bis 254 Zeichen haben.", same_password: "Das ist schon das jetzige Passwort.", unequal: "Die beiden Passwörter sind verschieden.", password_unsure: "Die Wallbox antwortet nicht mehr, deshalb ist unklar, welches Passwort gilt. Probiere das neue in ihrer Weboberfläche. Klappt es dort, trag es unter Einstellungen → Geräte & Dienste → OpenWallbox → ⋮ → „Neu konfigurieren“ ein.", bad_price: "Gib einen Preis zwischen 0 und 100 ein.", only_way: "Ohne den Hotspot wäre die Wallbox nicht mehr erreichbar.", not_custom: "Eigene Werte gelten nur, wenn die DIP-Schalter auf eigene Messspulen stehen.",
      invalid_ratio: "Gib eine ganze Zahl von 500 bis 10000 ein.", invalid_rated: "Gib eine ganze Zahl von 30 bis 200 ein.", rated_too_low: "Das ist weniger als der Höchststrom des Gebäudes.", ratio_too_low: "Für diesen Primärstrom ist das Windungsverhältnis zu klein.", not_found: "Das Gerät ist nicht mehr zu finden. Suche noch einmal.", no_sensor: "Diesen Sensor gibt es nicht mehr.", wrong_unit: "Dieser Sensor hat die falsche Einheit.",
    },
    lanChange: "LAN einrichten", cellularChange: "Mobilfunk ändern", hotspot: "Einrichtungs-Hotspot", hotspotChange: "Hotspot einstellen", rfid: "Kartenfreigabe (RFID)", load: "Lastmanagement", loadChange: "Lastmanagement und DIP-Schalter ansehen", view: "Ansehen", parts: { net: "Verbindungen", charge: "Laden", device: "Bedienung", about: "Über diese Wallbox" },
    lanNoCable: "Kein Kabel angeschlossen", lanAsk: "Die Wallbox übernimmt diese Einstellungen für das LAN-Kabel. Passen sie nicht zu deinem Netzwerk, ist sie über das Kabel nicht mehr erreichbar.", lanDo: "Übernehmen", lanAuto: "Die Wallbox bekommt ihre Adresse vom Router.",
    lanBusy: "Die Wallbox übernimmt die Einstellungen. Das dauert bis zu einer Minute. Schalte sie jetzt nicht aus.",
    lanOut: {
      connected: () => "Die Wallbox hat die neuen LAN-Einstellungen übernommen.", moved: h => `Die Wallbox hat die neuen LAN-Einstellungen übernommen. Home Assistant nutzt jetzt ihre neue Adresse ${h}.`,
      unconfirmed: h => `Ob die Wallbox die Einstellungen übernommen hat, ließ sich nicht feststellen. Antwortet sie nicht mehr unter ${h}, sieh im Router nach ihrer neuen Adresse und trag sie unter Einstellungen → Geräte & Dienste → OpenWallbox → ⋮ → „Neu konfigurieren“ ein.`,
    },
    cellularOn: "Die Wallbox verbindet sich dann über das Mobilfunknetz mit dem Internet.", cellularOff: "Ohne Mobilfunk kommt die Wallbox nur noch über WLAN oder LAN ins Internet. Home Assistant erreicht sie weiter wie bisher.", turnOn: "Einschalten", turnOff: "Ausschalten",
    cellularBusy: "Die Wallbox stellt den Mobilfunk um. Das dauert bis zu einer Minute.", cellularDone: on => on ? "Mobilfunk ist eingeschaltet. Bis die Verbindung steht, kann es etwas dauern." : "Mobilfunk ist ausgeschaltet.", cellularPending: "Die Wallbox meldet die Änderung noch nicht. Sieh in ein paar Minuten noch einmal nach.",
    hotspotAsk: "Den Hotspot brauchst du nur, um die Wallbox ohne Heimnetz einzurichten. Von Home Assistant aus lässt er sich nicht wieder öffnen. Laut Handbuch ist er nach jedem Neustart der Wallbox wieder offen.", hotspotAuto: ["Automatisch abschalten", "Ist der Hotspot nach einem Neustart wieder offen, schaltet Home Assistant ihn ab, sobald die Wallbox 5 Minuten lang über dein Heimnetz erreichbar ist. Findet sie nicht ins Heimnetz, bleibt er offen."], hotspotNow: "Jetzt abschalten", hotspotSelf: "wird automatisch abgeschaltet", hotspotOnly: "Die Wallbox ist weder per WLAN noch per LAN verbunden. Ohne den Hotspot wäre sie nicht mehr erreichbar. Richte zuerst WLAN oder LAN ein.", hotspotBusy: "Der Hotspot wird abgeschaltet …", hotspotDone: "Der Hotspot ist abgeschaltet.", hotspotPending: "Die Wallbox meldet den Hotspot noch als offen. Sieh in ein paar Minuten noch einmal nach.",
    check: n => `Bitte prüfen: ${n}`, upTo: a => `bis ${a} A je Phase`, alerts: { invalid: "Die DIP-Schalter in der Wallbox stehen auf einer ungültigen Kombination. Lass sie von einer Elektrofachkraft prüfen.", both: "Messspulen und Energiemanager sind gleichzeitig eingerichtet. Dafür ist die Wallbox laut Hersteller nicht gedacht.", rated: "Die Messspule ist für weniger Strom ausgelegt, als für das Gebäude eingestellt ist. Lass das von einer Elektrofachkraft prüfen." },
    powerText: "Mit Messspulen am Hausanschluss drosselt die Wallbox das Laden, bevor der eingestellte Höchststrom des Gebäudes überschritten wird.", dipA: "Gruppe A", dipB: "Gruppe B", dipAText: "1 bis 4: Messspule, 5: Erdschlussüberwachung", dipBText: "Ladestrom und Höchststrom des Gebäudes", dipSay: (g, on) => `${g}: ${on ? `Schalter ${on} an` : "alle Schalter aus"}`, dipFoot: "Die Schalter sitzen im Gehäuse der Wallbox. Umstellen darf sie nur eine Elektrofachkraft.",
    coil: "Messspule", coilNone: "Keine eingestellt", coilOwn: "Eigene Werte", ratio: "Windungsverhältnis", rated: "Primärstrom der Messspule", building: "Höchststrom des Gebäudes je Phase", noLimit: "Keiner eingestellt", ground: "Erdschlussüberwachung", notMeant: "Nicht vorgesehen",
    coilsDo: "Werte ändern", ratioLabel: "Windungsverhältnis, 1 zu …", ratedLabel: "Primärstrom in A", ratioHint: "500 bis 10000. Steht auf der Messspule.", ratedHint: "30 bis 200 A. Steht auf der Messspule.", coilsAsk: "Falsche Werte setzen den Überlastschutz außer Kraft: Die Wallbox misst dann zu wenig Strom und lädt weiter, obwohl der Hausanschluss überlastet ist. Übernimm nur Werte, die auf der Messspule stehen. Im Zweifel frag eine Elektrofachkraft.", coilsSave: "Werte übernehmen", coilsBusy: "Die Wallbox übernimmt die Werte …", coilsDone: "Die Wallbox hat die Werte übernommen.", coilsUnsure: "Die Wallbox meldet die neuen Werte noch nicht. Sieh gleich noch einmal nach.",
    password: "Passwort der Wallbox", passwordChange: "Passwort der Wallbox ändern", newPassword: "Neues Passwort", repeat: "Neues Passwort wiederholen", passwordRule: "8 bis 254 Zeichen.",
    passwordAsk: "Danach gilt nur noch das neue Passwort, auch in der Weboberfläche der Wallbox. Notiere es, bevor du weitermachst. Home Assistant übernimmt es gleich mit. Vergisst du es, setzt du es mit der PUK vom Aufkleber zurück.", passwordDo: "Passwort ändern", passwordBusy: "Das Passwort wird geändert …", passwordDone: "Das neue Passwort gilt. Home Assistant nutzt es schon.",
    notify: "Benachrichtigungen", notifyChange: "Benachrichtigungen einstellen", notesOn: n => n ? `${n} von 4 an` : "Aus", notifyLoad: "Einstellungen werden geladen …",
    notes: { done: ["Laden beendet", "Beim Abstecken, oder wenn 10 Minuten lang nicht mehr geladen wird. Beim Laden mit Solarstrom kann das auch eine Pause sein."], offline: ["Wallbox nicht erreichbar", "Wenn sie 5 Minuten lang nicht antwortet."], dip: ["DIP-Schalter ungültig", "Wenn die Schalter in der Wallbox auf einer ungültigen Kombination stehen."], hems: ["Energiemanager nicht verbunden", "Wenn die Verbindung zum gekoppelten Energiemanager, etwa EVCC, 5 Minuten lang fehlt. Er kann die Wallbox dann nicht steuern."] }, notifyNeeds: "Dafür musst du zuerst die Ladeleistung verknüpfen.",
    notifyTo: "Senden an", notifyHere: "Home Assistant (Glocke in der Seitenleiste)", notifyHint: "Handys erscheinen hier, sobald die Home-Assistant-App darauf angemeldet ist.", notifyTest: "Test senden", notifySent: "Test gesendet.", notifyFailed: "Das Gerät hat den Test nicht angenommen. Er steht jetzt in Home Assistant.",
    checkup: "Wallbox-Check", checkOk: "Alles in Ordnung", checkHints: n => n === 1 ? "1 Hinweis" : `${n} Hinweise`, checkLevel: { ok: "In Ordnung", mild: "Hinweis", bad: "Problem" }, checkSpan: n => n >= 30 ? "in den letzten 30 Tagen" : n === 1 ? "seit gestern" : n < 1 ? "seit heute" : `in den letzten ${n} Tagen`,
    checkNames: { reach: "Erreichbarkeit", net: "Verbindung", address: "IP-Adresse", eebus: "Energiemanager", load: "Lastmanagement", hotspot: "Einrichtungs-Hotspot" },
    checkSay: { offline: "Die Wallbox antwortet gerade nicht.", noOut: x => `Keine Ausfälle ${x}`, outs: (n, long, x) => `${n === 1 ? "1 Ausfall" : `${n} Ausfälle`} ${x}, ${n === 1 ? "" : "zusammen "}${long}`, outMany: " Prüfe Stromversorgung, WLAN-Empfang und Router.", cable: "Per Kabel", wifi: "WLAN, ohne Abbrüche", wifiPlain: "WLAN", wifiBad: "Im WLAN gab es zuletzt Ausfälle oder Abbrüche. Ein Netzwerkkabel ist zuverlässiger.", fixed: "Fest eingestellt", router: "Vom Router, unverändert", routerPlain: "Vom Router", moved: "Die Adresse hat zuletzt gewechselt. Vergib der Wallbox im Router eine feste, sonst findet EVCC sie womöglich nicht mehr.", up: "Verbunden", paired: "Gekoppelt", down: "Gerade nicht verbunden. Er kann die Wallbox nicht steuern.", drops: (n, x) => `Die Verbindung fehlte ${n}-mal ${x}, jeweils länger als 5 Minuten.`, loadOk: "Keine Auffälligkeiten", apOn: "Offen. Nach dem Einrichten brauchst du ihn nicht mehr. Ein Neustart der Wallbox schaltet ihn wieder ein.", apAuto: "Offen. Home Assistant schaltet ihn ab, sobald die Wallbox 5 Minuten lang über dein Heimnetz erreichbar ist.", apOff: "Ausgeschaltet" },
    restart: "Automatischer Neustart", restartOn: "Eingeschaltet", restartOff: "Ausgeschaltet", restartChanged: "Angehalten: Die Ladeleistung ist jetzt mit einem anderen Sensor verknüpft. Bestätige ihn neu.", restartFlags: { on: ["Automatisch neu starten", "Wenn der Energiemanager 30 Minuten lang nicht verbunden ist. Höchstens einmal am Tag, und erst wieder, wenn er danach verbunden war."], own: ["Eigener Stromzähler", n => `„${n}“ misst mit einem eigenen Zähler, nicht über die Wallbox. Ohne ihn ist nicht sicher, ob gerade ein Auto lädt. Lass das im Zweifel aus.`] },
    restartCloud: "Die verknüpfte Ladeleistung kommt aus der Elli-Cloud und damit von der Wallbox selbst. Ist die Wallbox nicht verbunden, fehlt auch dieser Wert, und niemand weiß sicher, ob gerade ein Auto lädt. Der automatische Neustart braucht deshalb einen eigenen Stromzähler.",
    restartFoot: "Die Wallbox startet nie neu, wenn ein Auto lädt oder angesteckt ist, oder wenn das unklar ist. Nach dem Neustart ist ihr Einrichtungs-Hotspot wieder offen.", restartNeeds: "Dafür musst du zuerst die Ladeleistung eines eigenen Stromzählers verknüpfen. Sonst ist nicht sicher, ob gerade ein Auto lädt.", diaryAuto: "Automatischer Neustart",
    diary: "Wallbox-Tagebuch", diaryNone: "Noch nichts passiert. Ausfälle und Änderungen an der Wallbox erscheinen hier von selbst.", diaryFail: "Das Tagebuch konnte nicht geladen werden.", diaryDays: "Letzte 30 Tage", diarySince: d => `Seit ${d}`, diaryOut: n => n === 1 ? "Ausfall" : "Ausfälle", diaryDown: "Nicht erreichbar", diaryMore: n => `${n} ältere anzeigen`, diaryLess: "Weniger anzeigen", diaryNow: "dauert an", diaryFrom: c => `Seit ${c}`, diaryOff: "aus", diaryAmps: "Je Phase",
    diaryKinds: { offline: "Nicht erreichbar", hems: "Energiemanager nicht verbunden", firmware: "Firmware geändert", wifi: "WLAN geändert", wifi_ip: "Neue IP-Adresse im WLAN", lan_ip: "Neue IP-Adresse im LAN", lan: ["LAN eingeschaltet", "LAN ausgeschaltet"], dip: "DIP-Schalter umgestellt", authorization: ["Kartenfreigabe eingeschaltet", "Kartenfreigabe ausgeschaltet"], eebus: ["Energiemanager gekoppelt", "Kopplung mit Energiemanager aufgehoben"], reboot: "Neustart über Home Assistant", hotspot: ["Einrichtungs-Hotspot wieder offen", "Einrichtungs-Hotspot abgeschaltet"] }, diaryClosed: "Einrichtungs-Hotspot automatisch abgeschaltet",
    logLast: "Letzte Ladevorgänge", logAll: "Alle anzeigen", log: "Ladeprotokoll", logNone: "Noch kein Ladevorgang aufgezeichnet. Neue Ladevorgänge erscheinen hier von selbst.", logLink: "Für das Ladeprotokoll braucht OpenWallbox die Ladeleistung, zum Beispiel aus EVCC.", logMonth: "Monat", logSum: "Geladen", logCount: "Ladevorgänge", logCost: "Kosten", logNow: c => `Läuft seit ${c}`, logFail: "Das Ladeprotokoll konnte nicht geladen werden.", logDelete: "Löschen", logSure: "Wirklich?", logDeleteOf: d => `Ladevorgang vom ${d} löschen`, minutes: (h, m) => h ? `${h} h ${m} min` : `${m} min`, days: n => `${n} Tage`, logPartly: n => n === 1 ? "Ein Ladevorgang hat keinen Preis und fehlt in den Kosten." : `${n} Ladevorgänge haben keinen Preis und fehlen in den Kosten.`,
    report: "Ladebericht", reportOne: "Ladevorgang", reportPrint: "Bericht drucken", reportCsv: "Als CSV-Datei speichern", reportMade: d => `Erstellt am ${d}`, reportNote: "Die Werte stammen aus den in Home Assistant verknüpften Sensoren. Der Bericht ist kein eichrechtlicher Nachweis.", reportOpen: "Ein laufender Ladevorgang ist nicht enthalten.", reportCols: { box: "Wallbox", start: "Beginn", end: "Ende", time: "Dauer", minutes: "Dauer (min)", vehicle: "Fahrzeug", kwh: "Energie (kWh)", price: "Preis je kWh", cost: "Kosten", sum: "Summe" },
    price: "Strompreis", priceChange: "Strompreis ändern", priceNone: "Nicht angegeben", priceLabel: c => `Preis je kWh in ${c}`, priceHint: "Zum Beispiel 0,32. Gilt ab jetzt und für bisherige Ladevorgänge ohne Preis. Leer lassen, um keine Kosten zu zeigen.",
    skiDevice: "Kennung (SKI) des Energiemanagers", skiOwn: "Kennung (SKI) dieser Wallbox", eebusLoad: "Kopplung wird abgefragt …", eebusUp: "Gekoppelt und verbunden", eebusDown: "Gekoppelt, gerade nicht verbunden", hemsUp: "verbunden", hemsDown: "nicht verbunden",
    unpair: "Kopplung aufheben", unpairAsk: n => `„${n}“ kann diese Wallbox dann nicht mehr steuern, zum Beispiel für das Laden mit Solarstrom, und bekommt keine Werte mehr von ihr. Um ihn wieder zu nutzen, musst du beide neu koppeln.`, unpaired: "Die Kopplung ist aufgehoben.",
    searching: "Die Wallbox sucht nach Energiemanagern …", foundNone: "Kein Energiemanager gefunden. Er muss eingeschaltet und im selben Netzwerk wie die Wallbox sein.", found: "Gefundene Geräte", compare: "Stimmt diese Kennung mit der überein, die dein Energiemanager anzeigt?", pair: "Koppeln",
    pairing: "Wird gekoppelt …", unpairing: "Kopplung wird aufgehoben …", pairedNow: "Gekoppelt. Verbindet sich der Energiemanager nicht, erlaube dort die Wallbox mit ihrer Kennung.",
    own: "OpenWallbox steuert selbst", ownText: "OpenWallbox kann die Wallbox ohne EVCC steuern: Laden stoppen und fortsetzen, Ladestrom einstellen, Ladeplan. Dafür koppelt es sich selbst als Energiemanager.", ownDo: "OpenWallbox koppeln", ownAsk: "Die Kopplung dauert bis zu 3 Minuten. Danach kann sich kein anderer Energiemanager mit dieser Wallbox verbinden, bis du die Steuerung wieder beendest.", ownBusy: "OpenWallbox koppelt sich mit der Wallbox. Das dauert bis zu 3 Minuten …",
    ownTaken: "OpenWallbox kann die Wallbox auch selbst steuern. Dafür musst du zuerst diese Kopplung aufheben, denn die Wallbox erlaubt nur einen Energiemanager.", ownCoils: "OpenWallbox kann diese Wallbox nicht selbst steuern. Mit Messspulen am Hausanschluss folgt sie keinem Energiemanager.", ownOn: "OpenWallbox steuert diese Wallbox.", ownStop: "Steuerung beenden", ownStopAsk: "OpenWallbox hebt seine Kopplung auf. Ein laufender Ladeplan endet, und die Wallbox lädt wieder ohne Vorgabe.", ownStopBusy: "Die Steuerung wird beendet …",
    ownErr: { running: "OpenWallbox steuert diese Wallbox schon.", taken: "An der Wallbox ist schon ein Energiemanager gekoppelt.", coils: "Mit Messspulen am Hausanschluss folgt die Wallbox keinem Energiemanager.", no_ski: "Die Wallbox nennt ihre Kennung nicht. Prüfe, ob EEBUS in ihrer Weboberfläche eingeschaltet ist.", not_found: "Die Wallbox hat OpenWallbox im Netzwerk nicht gefunden. Beide müssen im selben Netzwerk sein. Läuft Home Assistant in Docker, braucht es das Host-Netzwerk.", not_connected: "Die Verbindung zur Wallbox kam nicht zustande. Die Kopplung ist wieder aufgehoben.", not_running: "OpenWallbox steuert diese Wallbox nicht." },
    ownDown: "OpenWallbox ist gerade nicht mit der Wallbox verbunden. Es versucht es weiter.", ownCtl: "Steuerung", ownGo: "Laden", ownHold: "Stopp", ownAmps: "Ladestrom je Phase", ownFree: "Ohne Grenze", ownMeter: "Diese Wallbox misst nicht, wie viel das Auto lädt. Leistung und Ladeprotokoll gibt es nur mit einem eigenen Stromzähler.", ownMeterDo: "Stromzähler verknüpfen", ownLimit: "Vorgabe je Phase", ownHeld: "gestoppt", ownMay: "darf laden",
    plan: "Ladeplan", planKwh: "Energie in kWh", planUntil: "Fertig bis", planKw: "Ladeleistung in kW", planDo: "Plan starten", planStop: "Plan beenden", planHint: { tariff: "Lädt in den günstigsten Stunden bis dahin.", none: "Lädt sofort und stoppt bei der gewünschten Energie. Mit einem dynamischen Stromtarif wählt der Plan die günstigsten Stunden." }, planErr: { kwh: "Gib 1 bis 200 kWh ein.", kw: "Gib 1 bis 22 kW ein.", until: "Gib eine Uhrzeit ein." },
    planState: { ready: "Fertig geladen", stuck: "Wallbox reagiert nicht", charging: "Lädt", car: "Wartet auf das Auto", may: "Auto darf laden", cheap: "Wartet auf günstigen Strom", start: "Startet" }, planTimed: "Die Wallbox misst nicht mit, deshalb rechnet der Plan nach Zeit: Energie geteilt durch Ladeleistung. Trag möglichst genau ein, mit wie viel kW dein Auto lädt.", planGuess: "Geladen, nach Zeit gerechnet", planOf: (a, b) => `${a} von ${b} kWh`, planDone: "Geladen", planCost: "Kosten, ungefähr", planShort: (time, kwh) => `Bis ${time} Uhr schafft die Wallbox nur etwa ${kwh} kWh. Sie lädt danach weiter, bis alles geladen ist.`, planStuck: "Die Wallbox lässt sich gerade nicht umschalten. OpenWallbox versucht es weiter.", planTimes: x => `Geladen wird ${x} Uhr.`, planReady: "Das Laden bleibt gestoppt, bis du das Auto absteckst oder den Plan beendest.",
    tariff: "Dynamischer Tarif", tariffNone: "Keiner, fester Preis", tariffHint: "Der Ladeplan nutzt diese Preise, und das Ladeprotokoll rechnet damit. Der Sensor muss den Endpreis mit Steuern und Netzentgelt liefern, sonst stimmen die Kosten nicht.", tariffMissing: "Hast du einen dynamischen Tarif? Richte zuerst dessen Integration ein, zum Beispiel Tibber, EPEX Spot oder Nord Pool. Dann kannst du die Preise hier auswählen.", tariffFix: "Zum Beispiel 0,32. Gilt für Ladevorgänge, zu denen der Tarif keinen Preis geliefert hat.",
    est: "berechnet", estNote: "Mit ≈ markierte Energie ist aus dem Ladestrom berechnet, nicht gemessen.", estCol: "Berechnet",
    bill: "Dienstwagen-Beleg", billText: "Für die steuerfreie Erstattung durch den Arbeitgeber, für den gewählten Monat.", billCar: "Fahrzeug", billAll: "Alle Ladevorgänge", billNoCar: "Ohne Fahrzeugnamen", billRate: "Abrechnung", billRates: { flat: "Strompreispauschale", own: "Eigener Strompreis" }, billFlat: (year, price) => `${year}: ${price} je kWh. Damit sind alle Stromkosten abgegolten.`, billFlatAsk: year => `Strompreispauschale ${year} in EUR je kWh`, billFlatHint: year => `Für ${year} ist noch kein Wert hinterlegt. Es ist der Strompreis für Haushalte mit 5.000 bis unter 15.000 kWh im 1. Halbjahr ${year - 1}, auf volle Cent abgerundet (Destatis, Tabelle 61243-0001).`, billOwn: "Dein Strompreis in EUR je kWh", billOwnHint: "Aus deinem Vertrag, mit anteiligem Grundpreis. Bei einem dynamischen Tarif der Durchschnitt des Monats. Den Vertrag oder die Rechnung musst du beilegen.",
    billName: "Name", billPlate: "Kennzeichen", billMeter: "Stromzähler", billMeterHint: "Bezeichnung oder Nummer. Alle drei Angaben sind freiwillig.", billNote: "Das Finanzamt verlangt die Strommenge aus einem eigenen Zähler, fest oder mobil, auch in Wallbox oder Auto. Der Elli Charger Connect hat keinen. Pauschale oder eigener Preis gilt immer für ein ganzes Kalenderjahr. Das ist keine Steuerberatung, kläre die Abrechnung mit deinem Arbeitgeber.", billEst: n => `${n === 1 ? "Ein Ladevorgang ist" : `${n} Ladevorgänge sind`} nur berechnet, nicht gemessen. Als Nachweis genügt das voraussichtlich nicht.`, billPrint: "Beleg drucken", billEmpty: "Für dieses Fahrzeug gibt es in diesem Monat keinen Ladevorgang.",
    billTitle: "Beleg über Ladestrom für einen Dienstwagen", billSpot: "Ladepunkt", billMonth: "Zeitraum", billKwh: "Geladene Energie", billPrice: "Preis je kWh", billSum: "Erstattungsbetrag", billBy: { flat: year => `Strompreispauschale ${year} nach Rn. 30 des BMF-Schreibens vom 11. November 2025 (IV C 5 - S 2334/00087/014/013)`, own: () => "Eigener Strompreis mit anteiligem Grundpreis nach Rn. 28 des BMF-Schreibens vom 11. November 2025 (IV C 5 - S 2334/00087/014/013). Nachweis des Stromanbieters liegt bei." }, billSource: "Die Strommengen stammen aus den in Home Assistant verknüpften Sensoren.", billSign: ["Datum", "Unterschrift"],
  },
  en: {
    home: "Wallboxes", history: "History", settings: "Settings", menu: "Menu", updated: "OpenWallbox has been updated. Reload the page to see the new version.", reload: "Reload",
    ok: "All good",
    reach: (n, all) => all === 1 ? "Wallbox reachable" : `${n} of ${all} wallboxes reachable`,
    offline: "not reachable", offlineLong: "The wallbox does not answer. Check its power and Wi-Fi.", newAddress: "New IP address? Enter it under ⋮ → “Reconfigure”.",
    charging: "charging", ready: "ready", idle: "not charging",
    max: "max.", peakShort: "Highest value", maxCurrent: "Max. charge current", phase3: "3-phase", phase1: "1-phase", dip: "Set with the DIP switches inside the wallbox.",
    box: "Wallbox",
    charge: "Charging", soc: "State of charge", session: "Charged", power: "Charging power",
    link: "Show charging power", linkText: "OpenWallbox cannot read live charging values from the wallbox. Link sensors, e.g. from EVCC.", total: "Charged in total",
    wifi: "Wi-Fi", eebus: "Energy manager", firmware: "Firmware", cellular: "Cellular", lan: "LAN", conn: "Connections", network: "Network", hostname: "Host name", mac_address: "MAC address", brand: "Manufacturer", model: "Model", apn: "Access point (APN)", rssi: "Signal", state: "Status", connected: "Connected", paired: "Paired", name: "Name",
    address: "Address in Home Assistant", netOpen: "Open the wallbox's web interface",
    ipv4_mode: "IP address assignment", ip_address: "IP address", subnet_mask: "Subnet mask", gateway: "Gateway", dns_server: "DNS server", ipAuto: "Automatic (DHCP)", ipFixed: "Fixed",
    none: "No wallbox set up yet", noneText: "Add your first wallbox with its IP address and configuration password.",
    add: "Add wallbox", current: "Current at the CT coils", peak: "Highest value per time slot, in amperes.",
    h6: "6 h", h24: "24 h", d7: "7 days", loading: "Loading …", noData: "There are no values for this period.", noHist: "The history could not be loaded.",
    look: "Appearance", lookFoot: "Applies to your user on all devices.", color: "Colour",
    green: "Green", blue: "Blue", amber: "Amber", rose: "Rose",
    language: "Language", unit: "Temperature unit", reboot: "Reboot", rebootSub: "The wallbox is unreachable for a moment afterwards.",
    rebootDo: "Reboot", rebootSure: "Really?", rebooted: "Reboot sent", device: "Open device", configure: "Configure",
    commboard: "Com board", powerboard: "Power board", failed: "That did not work", diag: "Diagnostics", diagSub: "For bug reports. Without password, addresses and serial numbers.", diagDo: "Download", diagOffline: "Download diagnostics", boxes: "Another wallbox",
    values: "Charging values", valuesChange: "Link charging values", valuesNone: "Not linked", valuesDo: "Link", save: "Save", saving: "Saving …", saved: "Saved",
    evccNow: "now", otherSensors: "Other sensors", nothing: "Do not show", now: v => `Now: ${v}`,
    valuesHint: { charge_power: "A sensor in W or kW.", vehicle_soc: "A sensor in %, from the car or EVCC.", session_energy: "Energy of the current charging session in kWh.", total_energy: "A meter in kWh that keeps counting.",
      charge_current: "A sensor in A. From EVCC this is the current it asks for.", current_l1: "Measured current in A.", current_l2: "Measured current in A.", current_l3: "Measured current in A.", active_phases: "A sensor with 1, 2 or 3.",
      vehicle: "A select or sensor with the name.", vehicle_connected: "A sensor that is on while a car is plugged in.", charge_mode: "A select, e.g. off, smart, now. It can be switched on the page." },
    valueNames: { total_energy: "Charged in total", charge_current: "Charge current", current_l1: "Current L1", current_l2: "Current L2", current_l3: "Current L3", active_phases: "Phases", vehicle: "Vehicle", vehicle_connected: "Vehicle plugged in", charge_mode: "Charging mode" },
    groups: { charge: "Charging", current: "Current and phases", car: "Vehicle and charging mode" }, linkedOf: (n, all) => n ? `${n} of ${all} chosen` : "Nothing chosen", linkedAll: n => n === 1 ? "1 value linked" : `${n} values linked`,
    twin: name => `The charging power is also linked to “${name}”, so both show the same values. Choose another charging point for one of them, or remove the link.`, taken: name => `already linked to ${name}`,
    misfitIs: (name, value) => `Linked is “${name}” (${value}).`, misfitAny: name => `The linked sensor does not fit: ${name}.`, currents: "Current per phase", phasesOf: n => `${n}-phase`, plugged: "plugged in", unplugged: "not plugged in", noCar: "No vehicle", guest: "Guest vehicle", since: x => `Since ${x}`, socUnknown: "State of charge unknown",
    modes: { off: "Off", smart: "Smart", pv: "Solar", minpv: "Min+Solar", now: "Now" },
    sources: {
      evcc_intg: { take: "Use a charging point from EVCC", list: "From EVCC", from: n => `From EVCC: ${n}`, not: "Not from EVCC", notText: "EVCC does not provide these values at the moment, or you chose a sensor of your own." },
      elli_cloud: { take: "Use a wallbox from the Elli cloud", list: "From the Elli cloud", from: n => `From the Elli cloud: ${n}`, not: "Not from the Elli cloud", notText: "The Elli cloud does not provide these values at the moment, or you chose a sensor of your own. The state of charge is available from the integration of your car, for example.", hint: "The values come over the internet, about every 2 minutes while charging." },
    },
    free: "Adjust individually", freePick: "Choose sensors individually",
    yes: "Yes", no: "No", unlink: "Remove links", unlinkAsk: "This wallbox then shows no charging values any more. The sensors themselves stay as they are.",
    evccOff: "EVCC has sensors for the current per phase, but they are disabled there.", evccOn: "Enable", evccWait: "Enabled. After saving it takes about a minute until values arrive.",
    misfit: { charge_power: "The linked sensor does not measure power.", vehicle_soc: "The linked sensor has no state of charge in %.", session_energy: "The linked sensor does not measure energy." },
    counter: "This is a total counter. It shows everything ever charged, not the current session.",
    change: "Change", manage: "Manage", close: "Close", cancel: "Cancel", back: "Back", next: "Next", done: "Done", retry: "Try again",
    wifiChange: "Change Wi-Fi", eebusChange: "Manage energy manager",
    scanning: "The wallbox is looking for networks …", rescan: "Search again", other: "Other network …", ssid: "Network name", wifiPassword: "Wi-Fi password", passwordHint: "The network has to use WPA2. The password is only sent to the wallbox.", show: "Show", hide: "Hide",
    dhcp: "Automatic", static: "Fixed address", staticHint: "Pick an address your router does not hand out to other devices.",
    wifiAsk: n => `The wallbox leaves its current Wi-Fi and connects to “${n}”. If that fails, it may only be reachable by LAN cable or through its own hotspot.`, wifiDo: "Connect now",
    wifiBusy: n => `The wallbox is connecting to “${n}”. This takes up to a minute. Do not switch it off now.`,
    out: {
      connected: n => `The wallbox is connected to “${n}”.`, moved: (n, h) => `The wallbox is connected to “${n}”. Home Assistant now uses its new address ${h}.`,
      not_connected: n => `The wallbox answers, but it is not connected to “${n}”. Check the password and try again.`,
      unconfirmed: (n, h) => `The wallbox has the new settings but does not answer at ${h}. If it got a new IP address, look it up in your router and enter it under Settings → Devices & services → OpenWallbox → ⋮ → “Reconfigure”. If it is not listed there either, connect it by LAN cable or through its hotspot and check the Wi-Fi password.`,
    },
    err: {
      invalid_ssid: "Enter the name of the network, at most 32 characters.", invalid_password: "A Wi-Fi password has 8 to 64 characters.", invalid_ip: "This is not a valid IP address.", invalid_mask: "This is not a valid subnet mask, for example 255.255.255.0.",
      invalid_gateway: "The gateway has to be another address in the same network.", address_in_use: "Another configured wallbox already uses this address.",
      offline: "The wallbox does not answer at the moment.", refused: "The wallbox refused this. Nothing was changed.", busy: "The wallbox is already changing its network settings.", no_cable: "There is no LAN cable in the wallbox at the moment.", cellular_refused: "The wallbox refused this. The provider may have locked the mobile network; then only its support can help.", short_password: "The password needs 8 to 254 characters.", same_password: "This already is the password.", unequal: "The two passwords differ.", password_unsure: "The wallbox stopped answering, so it is not clear which password applies. Try the new one in its web interface. If it works there, enter it under Settings → Devices & services → OpenWallbox → ⋮ → “Reconfigure”.", bad_price: "Enter a price between 0 and 100.", only_way: "Without the hotspot the wallbox could no longer be reached.", not_custom: "Own values only apply when the DIP switches are set to your own measuring coils.",
      invalid_ratio: "Enter a whole number from 500 to 10000.", invalid_rated: "Enter a whole number from 30 to 200.", rated_too_low: "This is less than the limit of the building.", ratio_too_low: "The turns ratio is too small for this rated current.", not_found: "The device can no longer be found. Search again.", no_sensor: "This sensor no longer exists.", wrong_unit: "This sensor has the wrong unit.",
    },
    lanChange: "Set up LAN", cellularChange: "Change mobile network", hotspot: "Setup hotspot", hotspotChange: "Set up the hotspot", rfid: "Card authorization (RFID)", load: "Load management", loadChange: "View load management and DIP switches", view: "View", parts: { net: "Connections", charge: "Charging", device: "Operation", about: "About this wallbox" },
    lanNoCable: "No cable connected", lanAsk: "The wallbox takes over these settings for its LAN cable. If they do not fit your network, it can no longer be reached by cable.", lanDo: "Apply", lanAuto: "The wallbox gets its address from the router.",
    lanBusy: "The wallbox is applying the settings. This takes up to a minute. Do not switch it off now.",
    lanOut: {
      connected: () => "The wallbox uses the new LAN settings.", moved: h => `The wallbox uses the new LAN settings. Home Assistant now uses its new address ${h}.`,
      unconfirmed: h => `It is not clear whether the wallbox took over the settings. If it no longer answers at ${h}, look up its new address in your router and enter it under Settings → Devices & services → OpenWallbox → ⋮ → “Reconfigure”.`,
    },
    cellularOn: "The wallbox then connects to the internet over the mobile network.", cellularOff: "Without the mobile network the wallbox reaches the internet only over Wi-Fi or LAN. Home Assistant reaches it as before.", turnOn: "Switch on", turnOff: "Switch off",
    cellularBusy: "The wallbox is switching the mobile network. This takes up to a minute.", cellularDone: on => on ? "The mobile network is on. It may take a while until it is connected." : "The mobile network is off.", cellularPending: "The wallbox does not report the change yet. Look again in a few minutes.",
    hotspotAsk: "You only need the hotspot to set up the wallbox without a home network. It cannot be opened again from Home Assistant. According to the manual it is open again after every restart of the wallbox.", hotspotAuto: ["Switch off automatically", "If the hotspot is open again after a restart, Home Assistant switches it off once the wallbox has been reachable through your home network for 5 minutes. If the wallbox does not find your home network, the hotspot stays open."], hotspotNow: "Switch off now", hotspotSelf: "switches off automatically", hotspotOnly: "The wallbox is connected neither by Wi-Fi nor by LAN. Without the hotspot it could no longer be reached. Set up Wi-Fi or LAN first.", hotspotBusy: "Switching off the hotspot …", hotspotDone: "The hotspot is off.", hotspotPending: "The wallbox still reports the hotspot as open. Look again in a few minutes.",
    check: n => `Please check: ${n}`, upTo: a => `up to ${a} A per phase`, alerts: { invalid: "The DIP switches in the wallbox are set to an invalid combination. Have them checked by an electrician.", both: "Measuring coils and an energy manager are set up at the same time. According to the manufacturer the wallbox is not meant for that.", rated: "The measuring coil is rated for less current than the limit set for the building. Have this checked by an electrician." },
    powerText: "With measuring coils at the house connection, the wallbox reduces charging before the limit set for the building is exceeded.", dipA: "Group A", dipB: "Group B", dipAText: "1 to 4: measuring coil, 5: ground fault monitoring", dipBText: "Charge current and limit of the building", dipSay: (g, on) => `${g}: ${on ? `switch ${on} on` : "all switches off"}`, dipFoot: "The switches are inside the wallbox. Only an electrician may change them.",
    coil: "Measuring coil", coilNone: "None set", coilOwn: "Own values", ratio: "Turns ratio", rated: "Rated current of the coil", building: "Limit of the building per phase", noLimit: "None set", ground: "Ground fault monitoring", notMeant: "Not intended",
    coilsDo: "Change values", ratioLabel: "Turns ratio, 1 to …", ratedLabel: "Rated current in A", ratioHint: "500 to 10000. Printed on the coil.", ratedHint: "30 to 200 A. Printed on the coil.", coilsAsk: "Wrong values disable the overload protection: the wallbox then measures too little current and keeps charging although the house connection is overloaded. Only enter values printed on the coil. If in doubt, ask an electrician.", coilsSave: "Apply values", coilsBusy: "The wallbox is applying the values …", coilsDone: "The wallbox uses the new values.", coilsUnsure: "The wallbox does not report the new values yet. Look again in a moment.",
    password: "Wallbox password", passwordChange: "Change the wallbox password", newPassword: "New password", repeat: "Repeat the new password", passwordRule: "8 to 254 characters.",
    passwordAsk: "After this only the new password works, also in the web interface of the wallbox. Write it down before you go on. Home Assistant takes it over right away. If you forget it, reset it with the PUK on the sticker.", passwordDo: "Change password", passwordBusy: "Changing the password …", passwordDone: "The new password is set. Home Assistant already uses it.",
    notify: "Notifications", notifyChange: "Set up notifications", notesOn: n => n ? `${n} of 4 on` : "Off", notifyLoad: "Loading the settings …",
    notes: { done: ["Charging finished", "When unplugged, or after 10 minutes without charging. With solar charging this can also be a pause."], offline: ["Wallbox not reachable", "When it has not answered for 5 minutes."], dip: ["DIP switches invalid", "When the switches in the wallbox are set to an invalid combination."], hems: ["Energy manager not connected", "When the paired energy manager, such as EVCC, has not been connected for 5 minutes. It cannot control the wallbox then."] }, notifyNeeds: "Link the charging power first.",
    notifyTo: "Send to", notifyHere: "Home Assistant (bell in the sidebar)", notifyHint: "Phones show up here once they are signed in with the Home Assistant app.", notifyTest: "Send a test", notifySent: "Test sent.", notifyFailed: "The device did not take the test. It is now shown in Home Assistant.",
    checkup: "Wallbox check", checkOk: "All good", checkHints: n => n === 1 ? "1 note" : `${n} notes`, checkLevel: { ok: "All good", mild: "Note", bad: "Problem" }, checkSpan: n => n >= 30 ? "in the last 30 days" : n === 1 ? "since yesterday" : n < 1 ? "since today" : `in the last ${n} days`,
    checkNames: { reach: "Reachability", net: "Connection", address: "IP address", eebus: "Energy manager", load: "Load management", hotspot: "Setup hotspot" },
    checkSay: { offline: "The wallbox does not answer right now.", noOut: x => `No outages ${x}`, outs: (n, long, x) => `${n === 1 ? "1 outage" : `${n} outages`} ${x}, ${long}${n === 1 ? "" : " in total"}`, outMany: " Check the power supply, the Wi-Fi reception and the router.", cable: "By cable", wifi: "Wi-Fi, without interruptions", wifiPlain: "Wi-Fi", wifiBad: "There were outages or interruptions on Wi-Fi lately. A network cable is more reliable.", fixed: "Set to a fixed one", router: "From the router, unchanged", routerPlain: "From the router", moved: "The address changed lately. Assign the wallbox a fixed one in the router, or EVCC may no longer find it.", up: "Connected", paired: "Paired", down: "Not connected right now. It cannot control the wallbox.", drops: (n, x) => `The connection was missing ${n} times ${x}, each time for more than 5 minutes.`, loadOk: "Nothing unusual", apOn: "Open. Once the wallbox is set up you no longer need it. A restart of the wallbox switches it on again.", apAuto: "Open. Home Assistant switches it off once the wallbox has been reachable through your home network for 5 minutes.", apOff: "Switched off" },
    restart: "Automatic restart", restartOn: "Switched on", restartOff: "Switched off", restartChanged: "Paused: the charging power is now linked to another sensor. Confirm it again.", restartFlags: { on: ["Restart automatically", "When the energy manager has not been connected for 30 minutes. At most once a day, and not again until it was connected in between."], own: ["Separate power meter", n => `“${n}” is measured by a separate meter, not by the wallbox. Without one it is not certain whether a car is charging. If in doubt, leave this off.`] },
    restartCloud: "The linked charging power comes from the Elli cloud, and so from the wallbox itself. If the wallbox is not connected, this value is missing, too, and nobody knows for certain whether a car is charging. The automatic restart therefore needs a separate power meter.",
    restartFoot: "The wallbox never restarts while a car is charging or plugged in, or when that is unclear. After the restart its setup hotspot is open again.", restartNeeds: "Link the charging power of a separate power meter first. Without it, it is not certain whether a car is charging.", diaryAuto: "Automatic restart",
    diary: "Wallbox diary", diaryNone: "Nothing has happened yet. Outages and changes to the wallbox show up here by themselves.", diaryFail: "The diary could not be loaded.", diaryDays: "Last 30 days", diarySince: d => `Since ${d}`, diaryOut: n => n === 1 ? "Outage" : "Outages", diaryDown: "Not reachable", diaryMore: n => `Show ${n} older`, diaryLess: "Show less", diaryNow: "ongoing", diaryFrom: c => `Since ${c}`, diaryOff: "off", diaryAmps: "Per phase",
    diaryKinds: { offline: "Not reachable", hems: "Energy manager not connected", firmware: "Firmware changed", wifi: "Wi-Fi changed", wifi_ip: "New IP address on Wi-Fi", lan_ip: "New IP address on LAN", lan: ["LAN switched on", "LAN switched off"], dip: "DIP switches changed", authorization: ["Card authorization switched on", "Card authorization switched off"], eebus: ["Energy manager paired", "Energy manager unpaired"], reboot: "Restart from Home Assistant", hotspot: ["Setup hotspot open again", "Setup hotspot switched off"] }, diaryClosed: "Setup hotspot switched off automatically",
    logLast: "Latest sessions", logAll: "Show all", log: "Charging log", logNone: "No charging session recorded yet. New ones show up here by themselves.", logLink: "For the charging log OpenWallbox needs the charging power, for example from EVCC.", logMonth: "Month", logSum: "Charged", logCount: "Sessions", logCost: "Costs", logNow: c => `In progress since ${c}`, logFail: "The charging log could not be loaded.", logDelete: "Delete", logSure: "Really?", logDeleteOf: d => `Delete the session of ${d}`, minutes: (h, m) => h ? `${h} h ${m} min` : `${m} min`, days: n => `${n} days`, logPartly: n => n === 1 ? "One session has no price and is missing in the costs." : `${n} sessions have no price and are missing in the costs.`,
    report: "Charging report", reportOne: "session", reportPrint: "Print report", reportCsv: "Save as CSV file", reportMade: d => `Created on ${d}`, reportNote: "The values come from the sensors linked in Home Assistant. This report is no proof under calibration law.", reportOpen: "A session in progress is not included.", reportCols: { box: "Wallbox", start: "Start", end: "End", time: "Duration", minutes: "Duration (min)", vehicle: "Vehicle", kwh: "Energy (kWh)", price: "Price per kWh", cost: "Cost", sum: "Total" },
    price: "Electricity price", priceChange: "Change the electricity price", priceNone: "Not set", priceLabel: c => `Price per kWh in ${c}`, priceHint: "For example 0.32. Applies from now on and to past sessions without a price. Leave it empty to show no costs.",
    skiDevice: "ID (SKI) of the energy manager", skiOwn: "ID (SKI) of this wallbox", eebusLoad: "Reading the pairing …", eebusUp: "Paired and connected", eebusDown: "Paired, not connected at the moment", hemsUp: "connected", hemsDown: "not connected",
    unpair: "Remove pairing", unpairAsk: n => `“${n}” can then no longer control this wallbox, for example for solar charging, and gets no more values from it. To use it again, you have to pair both anew.`, unpaired: "The pairing was removed.",
    searching: "The wallbox is looking for energy managers …", foundNone: "No energy manager found. It has to be switched on and in the same network as the wallbox.", found: "Devices found", compare: "Does this ID match the one your energy manager shows?", pair: "Pair",
    pairing: "Pairing …", unpairing: "Removing the pairing …", pairedNow: "Paired. If the energy manager does not connect, allow the wallbox there with its ID.",
    own: "OpenWallbox takes control", ownText: "OpenWallbox can control the wallbox without EVCC: stop and resume charging, set the charge current, charging plan. For this it pairs itself as the energy manager.", ownDo: "Pair OpenWallbox", ownAsk: "Pairing takes up to 3 minutes. After that no other energy manager can connect to this wallbox until you end the control again.", ownBusy: "OpenWallbox is pairing with the wallbox. This takes up to 3 minutes …",
    ownTaken: "OpenWallbox can also control the wallbox itself. For that you have to remove this pairing first, because the wallbox allows only one energy manager.", ownCoils: "OpenWallbox cannot control this wallbox itself. With measuring coils at the house connection it follows no energy manager.", ownOn: "OpenWallbox controls this wallbox.", ownStop: "End control", ownStopAsk: "OpenWallbox removes its pairing. A running charging plan ends, and the wallbox charges without a limit again.", ownStopBusy: "Ending the control …",
    ownErr: { running: "OpenWallbox already controls this wallbox.", taken: "An energy manager is already paired with the wallbox.", coils: "With measuring coils at the house connection the wallbox follows no energy manager.", no_ski: "The wallbox does not tell its ID. Check that EEBUS is switched on in its web interface.", not_found: "The wallbox did not find OpenWallbox in the network. Both have to be in the same network. If Home Assistant runs in Docker, it needs the host network.", not_connected: "The connection to the wallbox could not be made. The pairing was removed again.", not_running: "OpenWallbox does not control this wallbox." },
    ownDown: "OpenWallbox is not connected to the wallbox at the moment. It keeps trying.", ownCtl: "Control", ownGo: "Charge", ownHold: "Stop", ownAmps: "Charge current per phase", ownFree: "No limit", ownMeter: "This wallbox does not measure how much the car charges. Power and charging log need a separate electricity meter.", ownMeterDo: "Link a meter", ownLimit: "Limit per phase", ownHeld: "stopped", ownMay: "may charge",
    plan: "Charging plan", planKwh: "Energy in kWh", planUntil: "Ready by", planKw: "Charging power in kW", planDo: "Start plan", planStop: "End plan", planHint: { tariff: "Charges in the cheapest hours until then.", none: "Charges at once and stops at the energy you want. With a dynamic electricity tariff the plan picks the cheapest hours." }, planErr: { kwh: "Enter 1 to 200 kWh.", kw: "Enter 1 to 22 kW.", until: "Enter a time." },
    planState: { ready: "Finished", stuck: "Wallbox does not react", charging: "Charging", car: "Waiting for the car", may: "Car may charge", cheap: "Waiting for cheap electricity", start: "Starting" }, planTimed: "The wallbox does not measure, so the plan goes by time: energy divided by charging power. Enter as exactly as you can how many kW your car charges with.", planGuess: "Charged, going by time", planOf: (a, b) => `${a} of ${b} kWh`, planDone: "Charged", planCost: "Costs, roughly", planShort: (time, kwh) => `By ${time} the wallbox only manages about ${kwh} kWh. It keeps charging after that until everything is charged.`, planStuck: "The wallbox cannot be switched at the moment. OpenWallbox keeps trying.", planTimes: x => `Charging ${x}.`, planReady: "Charging stays stopped until you unplug the car or end the plan.",
    tariff: "Dynamic tariff", tariffNone: "None, fixed price", tariffHint: "The charging plan uses these prices, and the charging log calculates with them. The sensor has to give the final price with taxes and grid fees, otherwise the costs are wrong.", tariffMissing: "Do you have a dynamic tariff? Set up its integration first, for example Tibber, EPEX Spot or Nord Pool. Then you can choose the prices here.", tariffFix: "For example 0.32. Applies to sessions for which the tariff gave no price.",
    est: "calculated", estNote: "Energy marked with ≈ is calculated from the charge current, not measured.", estCol: "Calculated",
    bill: "Company car receipt", billText: "For the tax-free refund by an employer in Germany, for the chosen month.", billCar: "Vehicle", billAll: "All sessions", billNoCar: "Without a vehicle name", billRate: "Settlement", billRates: { flat: "Flat electricity rate", own: "Own electricity price" }, billFlat: (year, price) => `${year}: ${price} per kWh. This covers all electricity costs.`, billFlatAsk: year => `Flat electricity rate ${year} in EUR per kWh`, billFlatHint: year => `There is no value for ${year} yet. It is the price for households with 5,000 to under 15,000 kWh in the first half of ${year - 1}, rounded down to full cents (Destatis, table 61243-0001).`, billOwn: "Your electricity price in EUR per kWh", billOwnHint: "From your contract, with the base fee pro rata. With a dynamic tariff the average of the month. You have to enclose the contract or the bill.",
    billName: "Name", billPlate: "Licence plate", billMeter: "Electricity meter", billMeterHint: "Name or number. All three are optional.", billNote: "The German tax office requires the energy from a separate meter, fixed or mobile, also one in the wallbox or the car. The Elli Charger Connect has none. Flat rate or own price always applies to a whole calendar year. This is no tax advice, settle the refund with your employer.", billEst: n => `${n === 1 ? "One session is" : `${n} sessions are`} only calculated, not measured. This will probably not be accepted as proof.`, billPrint: "Print receipt", billEmpty: "There is no session of this vehicle in this month.",
    billTitle: "Receipt for charging a company car", billSpot: "Charging point", billMonth: "Period", billKwh: "Charged energy", billPrice: "Price per kWh", billSum: "Refund", billBy: { flat: year => `Flat electricity rate (Strompreispauschale) ${year} under no. 30 of the BMF letter of 11 November 2025 (IV C 5 - S 2334/00087/014/013)`, own: () => "Own electricity price with the base fee pro rata under no. 28 of the BMF letter of 11 November 2025 (IV C 5 - S 2334/00087/014/013). Proof of the electricity supplier is enclosed." }, billSource: "The energy values come from the sensors linked in Home Assistant.", billSign: ["Date", "Signature"],
  },
};

const DOMAIN = "openwallbox";
const LOOK_KEY = "openwallbox_look";  // saved per Home Assistant user (frontend/set_user_data)
const BILL_KEY = "openwallbox_receipt";  // what was typed into the receipt for a company car, for this user only
const FLAT = { 2026: 0.34, 2027: 0.32 };  // EUR per kWh, Destatis 61243-0001: 34.36 and 32.14 ct in the first half of the year before, rounded down
const COLORS = ["green", "blue", "amber", "rose"];
const CONFIG_URL = `/config/integrations/integration/${DOMAIN}`;
const RANGES = { h6: 6, h24: 24, d7: 168 };
const PHASES = ["ct_l1", "ct_l2", "ct_l3"];
const CHARGING_W = 50, FLOW_A = 1;  // below that a charger only idles, and a phase is not used
const IP_FIELDS = ["ip_address", "subnet_mask", "gateway", "dns_server"];
// What can be linked: which domains and units it may have (as in const.py; no units: it must not have one), and what the integrations of EVCC and
// of the Elli cloud (TommyMann1234/ha-elli-cloud) call it.
const amps = n => ({ dom: ["sensor"], units: ["A"], evcc: [`chargecurrents_${n}`] }), kwh = (elli, ...evcc) => ({ dom: ["sensor"], units: ["Wh", "kWh", "MWh"], evcc, elli: [elli] });
const KINDS = {
  charge_power: { dom: ["sensor"], units: ["W", "kW", "MW"], evcc: ["chargepower"], elli: ["charge_power"] }, vehicle_soc: { dom: ["sensor"], units: ["%"], evcc: ["vehiclesoc"] },
  session_energy: kwh("session_energy", "sessionenergy", "chargedenergy"), total_energy: kwh("total_energy", "chargetotalimport"),
  charge_current: { dom: ["sensor"], units: ["A"], evcc: ["chargecurrent"] }, current_l1: amps(0), current_l2: amps(1), current_l3: amps(2),
  active_phases: { dom: ["sensor"], units: [], evcc: ["phasesactive", "phasesenabled"] },
  vehicle: { dom: ["select", "input_select", "sensor"], units: [], evcc: ["vehiclename"] }, vehicle_connected: { dom: ["binary_sensor"], units: [], evcc: ["connected"], elli: ["vehicle_connected"] },
  charge_mode: { dom: ["select", "input_select"], units: [], evcc: ["mode", "mode_alt"] },
};
const LINKS = Object.keys(KINDS), CURRENTS = ["current_l1", "current_l2", "current_l3"], EVCC = "evcc_intg", ELLI = "elli_cloud";
const SOURCES = [EVCC, ELLI], gives = (source, k) => (source === EVCC ? KINDS[k].evcc : KINDS[k].elli) || [];
const GROUPS = { charge: ["charge_power", "vehicle_soc", "session_energy", "total_energy"], current: ["charge_current", ...CURRENTS, "active_phases"], car: ["vehicle", "vehicle_connected", "charge_mode"] };
const PLUGS = [undefined, null, "plug", "connectivity", "occupancy", "presence"];
const SESSION_MAX = 300;  // kWh; no car takes that much at once, so it is a counter of everything ever charged
const DEAD = new Set(["unavailable", "unknown"]);

const ESC = { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" };
const esc = v => String(v ?? "").replace(/[&<>"']/g, c => ESC[c]);
const clamp = (v, a, b) => Math.min(b, Math.max(a, v));
const icon = d => `<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${d}</svg>`;
const I = {
  home: icon('<rect x="6" y="3" width="12" height="13" rx="3"/><path d="M12.5 6l-2.5 4h4l-2.5 4M12 16v2a3 3 0 0 0 3 3h3"/>'),
  history: icon('<path d="M4 4v16h16"/><path d="M7 15l4-5 3 3 5-7"/>'),
  settings: icon('<path d="M4 7h10M18 7h2M4 17h2M10 17h10"/><circle cx="16" cy="7" r="2"/><circle cx="8" cy="17" r="2"/>'),
  menu: icon('<path d="M4 7h16M4 12h16M4 17h16"/>'), check: icon('<path d="M5 12.5l4.5 4.5L19 7.5"/>'), alert: icon('<path d="M12 4 2.8 20h18.4zM12 10.5v4.500M12 17.500v.01"/>'),
  plus: icon('<path d="M12 5v14M5 12h14"/>'), wifi: icon('<path d="M2.5 9a14 14 0 0 1 19 0M6 12.8a9 9 0 0 1 12 0M9.3 16.4a4 4 0 0 1 5.4 0M12 20v.01"/>'),
  eebus: icon('<path d="M3 11l9-7 9 7M6 9.5V20h12V9.5M12.5 10l-2 3.5h3l-2 3.5"/>'), firmware: icon('<rect x="6" y="6" width="12" height="12" rx="2"/><path d="M9 2v4M15 2v4M9 18v4M15 18v4M2 9h4M2 15h4M18 9h4M18 15h4"/>'),
  lan: icon('<rect x="9" y="3" width="6" height="5" rx="1"/><rect x="3" y="16" width="6" height="5" rx="1"/><rect x="15" y="16" width="6" height="5" rx="1"/><path d="M12 8v4M6 16v-4h12v4"/>'), max: icon('<path d="M4 17a8 8 0 1 1 16 0M12 17l3.500-5"/>'), more: icon('<path d="M6 9.500l6 6 6-6"/>'),
  cellular: icon('<path d="M5 20v-4M10 20v-8M15 20V8M20 20V4"/>'), link: icon('<path d="M10 14a4 4 0 0 0 6 .4l3-3a4 4 0 0 0-5.700-5.700l-1.500 1.500M14 10a4 4 0 0 0-6-.4l-3 3a4 4 0 0 0 5.700 5.700l1.500-1.500"/>'),
};

const NOBODY = new Set(["null", "none", ""]);  // what EVCC reports without a known vehicle
const calm = matchMedia("(prefers-reduced-motion: reduce)");
// A changed figure: only its new digits roll in. The text is right at once, only its picture moves.
function roll(el, s) {
  const old = el.textContent; if (old === s) return;
  el.textContent = s;
  if (calm.matches || document.hidden || !/\d/.test(old) || !/\d/.test(s) || !el.offsetWidth) return;
  const val = x => parseFloat(x.replace(/[^\d.,-]/g, "").replace(",", ".")), up = !(val(s) < val(old)), a = [...old], b = [...s], runs = [];
  const parts = b.map((ch, i) => {
    const o = a[i - b.length + a.length]; if (!/\d/.test(ch) || !/\d/.test(o || "") || o === ch) return ch;
    const box = document.createElement("span"), one = document.createElement("span");
    box.className = up ? "roll" : "roll down"; one.dataset.o = o; one.textContent = ch; box.append(one); runs.push(one); return box;
  });
  if (!runs.length) return;
  el.replaceChildren(...parts); const turn = el._roll = {};
  Promise.all(runs.map(x => x.animate([{ transform: `translateY(${up ? 100 : -100}%)` }, { transform: "none" }], { duration: 420, easing: "cubic-bezier(.2,.8,.2,1)" }).finished))
    .then(() => { if (el._roll === turn) el.textContent = el.textContent; }, () => {});
}

// Bring `from` in line with `to`, touching only what differs: focus, scrolling and running animations survive an update.
function morph(from, to) {
  const a = [...from.childNodes], b = [...to.childNodes];
  b.forEach((n, i) => {
    const o = a[i];
    if (!o) { from.appendChild(n); return; }
    if (o.nodeType !== n.nodeType || o.nodeName !== n.nodeName || (o.dataset && o.dataset.key !== n.dataset.key)) { from.replaceChild(n, o); return; }
    if (n.nodeType !== 1) { if (o.data !== n.data) o.data = n.data; return; }
    for (const { name } of [...o.attributes]) if (!n.hasAttribute(name)) o.removeAttribute(name);
    for (const { name, value } of n.attributes) if (o.getAttribute(name) !== value) o.setAttribute(name, value);
    if ("roll" in n.dataset) roll(o, n.textContent); else morph(o, n);
  });
  a.slice(b.length).forEach(n => n.remove());
}

const STYLE = `
:host {
  --fs-xs: 12px; --fs-s: 13px; --fs-m: 14px; --fs-l: 16px; --fs-xl: 19px; --fs-2xl: 22px; --fs-3xl: 28px; --fs-4xl: 34px;
  --bg: #eef1f4; --surface: #fff; --surface-solid: #fff; --line: rgba(20,32,45,.1); --fg: #14202d; --fg-2: #4b5866; --fg-3: #505d6a;
  --accent: #125c4f; --on-accent: #fff; --ok-fill: #1a855b; --warm: #a5410f; --danger: #b02e2e; --amber: #d08700; --live: #1c8f5a;
  --p1: #a8571a; --p2: #1f5fae; --p3: #7a3f98;
  --font: -apple-system, BlinkMacSystemFont, "SF Pro Text", system-ui, "Segoe UI", Roboto, sans-serif;
  --font-display: -apple-system, BlinkMacSystemFont, "SF Pro Display", system-ui, "Segoe UI", Roboto, sans-serif;
  display: block; container: page / inline-size; min-height: 100%; overflow-x: clip; background: var(--bg); color: var(--fg); font: 16px/1.45 var(--font); -webkit-tap-highlight-color: transparent;
}
:host([dark]) { --fg: #eef2f5; --fg-2: #a3afbb; --fg-3: #98a4b0; --line: rgba(255,255,255,.09); --accent: #3cc3ab; --on-accent: #0c1a17; --ok-fill: #1f8f63;
  --warm: #f07b4a; --danger: #f47c7c; --amber: #f2b441; --live: #45c988; --p1: #e59a5c; --p2: #6fa8ef; --p3: #c69be0; color-scheme: dark; }
* { box-sizing: border-box; }
button, select { font: inherit; color: inherit; } a { color: inherit; }
[hidden] { display: none !important; }
:focus-visible { outline: 2px solid var(--accent); outline-offset: 2px; border-radius: 12px; }
.num { font-variant-numeric: tabular-nums; }
.page { max-width: 1400px; margin: 0 auto; display: grid; grid-template-columns: minmax(0, 1fr); gap: 20px;
  padding: calc(20px + env(safe-area-inset-top, 0px)) max(16px, env(safe-area-inset-right, 0px)) calc(48px + env(safe-area-inset-bottom, 0px)) max(16px, env(safe-area-inset-left, 0px)); }
.head { display: flex; flex-wrap: wrap; align-items: center; gap: 10px 14px; min-height: 52px; } .ttl { display: flex; align-items: center; gap: 6px; margin-right: auto; min-width: 0; }
.head h1 { font: 700 var(--fs-2xl)/1.1 var(--font-display); letter-spacing: -.02em; margin: 0; }
.sub { display: flex; align-items: center; gap: 8px; margin: 5px 0 0; font-size: var(--fs-s); line-height: 1.35; color: var(--fg-2); } .sub .lamp { background: var(--ok-fill); } .sub.bad { color: var(--danger); font-weight: 600; } .sub.bad .lamp { background: var(--danger); }
.menu { width: 44px; height: 44px; border: 0; background: none; cursor: pointer; display: grid; place-items: center; margin-left: -10px; } .menu svg { width: 24px; height: 24px; }
.tabs { display: flex; gap: 2px; padding: 3px; border-radius: 12px; background: var(--line); }
.tabs button { border: 0; background: transparent; padding: 7px 14px; border-radius: 9px; font-size: var(--fs-s); font-weight: 600; color: var(--fg-2); cursor: pointer; transition: color 160ms ease; }
.tabs button[aria-selected="true"] { background: var(--surface-solid); color: var(--fg); box-shadow: 0 1px 3px rgba(0,0,0,.12); }
.tabs svg { display: none; width: 22px; height: 22px; }
.fresh { display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 10px 16px; padding: 14px 20px; } .fresh p { margin: 0; flex: 1 1 240px; font-size: var(--fs-s); }
.view { display: grid; grid-template-columns: minmax(0, 1fr); gap: 20px; }
.card { position: relative; min-width: 0; border-radius: 26px; padding: 20px; background: var(--surface); }
.chip { display: inline-flex; align-items: center; gap: 8px; padding: 8px 16px; border-radius: 12px; border: 1px solid transparent; background: var(--surface); font-size: var(--fs-s); color: var(--fg); text-decoration: none; }
button.chip, a.chip { cursor: pointer; min-height: 40px; font-weight: 600; } .chip b { color: var(--fg); font-weight: 600; } .chip svg { color: var(--accent); flex: none; }
.label { display: block; font-size: var(--fs-s); font-weight: 650; }
.hint { margin: 0; font-size: var(--fs-xs); color: var(--fg-3); }
.link { display: inline-flex; align-items: center; min-height: 40px; border: 0; background: none; padding: 0; color: var(--accent); font-size: var(--fs-s); font-weight: 600; cursor: pointer; text-decoration: none; }
@media (hover: hover) { .tabs button:hover, button.chip:hover, a.chip:hover, a.chip:hover b, button.chip:hover b, .tile:hover .nm, .read:hover b, .meter:hover b, .fact:hover .huge, .seg button:hover { color: var(--accent); } .link:hover { text-decoration: underline; } }
.nb { white-space: nowrap; }
/* wallbox tiles */
.tiles { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 280px), 1fr)); gap: 14px; }
.tile { display: grid; grid-template-columns: minmax(0, 1fr) auto; align-items: center; gap: 4px 14px; text-align: left; border: 0; font: inherit; color: inherit; cursor: pointer; padding: 14px 20px; min-height: 80px; border-radius: 22px; }
.tile .nm, .tile .st { grid-column: 1; } .tile .nm { align-self: end; font-size: var(--fs-l); font-weight: 650; overflow-wrap: anywhere; } .tile .st { align-self: start; display: flex; align-items: center; gap: 8px; font-size: var(--fs-s); color: var(--fg-2); }
.tile .big { grid-column: 2; grid-row: 1 / span 2; font: 700 var(--fs-3xl)/1 var(--font-display); letter-spacing: -.03em; white-space: nowrap; } .big small { font-size: .55em; font-weight: 650; letter-spacing: 0; color: var(--fg-2); margin-left: 4px; } .tile .cap { grid-column: 2; grid-row: 1 / span 2; font-size: var(--fs-s); color: var(--fg-2); white-space: nowrap; }
.lamp { flex: none; width: 9px; height: 9px; border-radius: 50%; background: var(--fg-3); } .lamp.on { background: var(--live); box-shadow: 0 0 0 3px color-mix(in srgb, var(--live) 25%, transparent); } .lamp.bad { background: var(--danger); }
.tile[aria-pressed="true"] { outline: 2px solid var(--accent); outline-offset: -2px; }
/* the wallbox and its charging */
.top { display: grid; grid-template-columns: minmax(0, 2fr) minmax(0, 1fr); gap: 20px; }
.c-head { display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 4px 12px; } .c-head h2 { margin: 0; font: 650 var(--fs-l)/1.3 var(--font-display); overflow-wrap: anywhere; }
.main { display: flex; flex-direction: column; } .main .unit { flex: 1; }
.unit { display: grid; grid-template-columns: 210px minmax(0, 1fr); gap: 34px; align-items: center; padding: 14px 8px 8px; }
.dev { display: block; width: 100%; height: auto; overflow: visible; } .dev .led { fill: #5b6670; transition: fill 600ms ease; } .dev .led.ok { fill: #e9eef2; } .dev .led.go { fill: #45c988; } .dev .led.bad { fill: #e25b5b; }
.dev .led.go { animation: breathe 3.2s ease-in-out infinite alternate; } @keyframes breathe { to { opacity: .45; } }
:host([dark]) .dev { filter: brightness(.88); } :host([dark]) .cab { stop-color: #56626d; } :host([dark]) .plug { fill: #6a7681; }
.meters { display: grid; gap: 4px; } .meters .label { margin-bottom: 6px; }
.meter { display: grid; grid-template-columns: 26px minmax(0, 1fr) 74px; align-items: center; gap: 12px; min-height: 48px; border: 0; background: none; padding: 0; text-align: left; cursor: pointer; }
.meter > span:first-child { font-size: var(--fs-s); font-weight: 600; color: var(--fg-2); } .meter b { text-align: right; font: 650 var(--fs-xl)/1 var(--font-display); letter-spacing: -.01em; white-space: nowrap; }
.track { position: relative; height: 12px; border-radius: 6px; overflow: hidden; background: var(--line); } .track::after { content: ""; position: absolute; inset: 0; border-radius: inherit; box-shadow: var(--carve); }
.track i { display: block; height: 100%; border-radius: 0 3px 3px 0; background: var(--accent); transform-origin: left; transform: scaleX(var(--v)); transition: transform .6s cubic-bezier(.2,.8,.2,1); }
/* while charging, light runs through every phase that carries current, a third of a turn apart like the phases themselves */
.track i { position: relative; overflow: hidden; } .track.flow i::after { content: ""; position: absolute; inset: 0; background: linear-gradient(90deg, transparent 10%, #ffffff61 50%, transparent 90%); transform: translateX(-100%); animation: flow 2.4s linear infinite; }
.flow.p2 i::after { animation-delay: -1.6s; } .flow.p3 i::after { animation-delay: -.8s; } @keyframes flow { to { transform: translateX(100%); } }
.scale { display: flex; justify-content: space-between; margin: 0 86px 0 38px; font-size: var(--fs-xs); color: var(--fg-3); }
.state { display: inline-flex; align-items: center; gap: 8px; font-size: var(--fs-s); font-weight: 600; color: var(--fg-2); }
.reads { display: grid; grid-auto-flow: column; grid-auto-columns: minmax(0, 1fr); margin-top: 16px; border-top: 1px solid var(--cut-d); box-shadow: inset 0 1px 0 var(--cut-l); padding-top: 14px; }
.read { display: grid; align-content: start; gap: 3px; min-width: 0; min-height: 44px; text-align: left; border: 0; border-left: 1px solid var(--cut-d); box-shadow: inset 1px 0 0 var(--cut-l); padding: 2px 14px; background: none; cursor: pointer; } .read:first-child { border-left: 0; box-shadow: none; padding-left: 0; }
.read span { display: flex; align-items: center; gap: 6px; font-size: var(--fs-xs); color: var(--fg-3); } .read svg { flex: none; width: 14px; height: 14px; } .read b { font-size: var(--fs-m); font-weight: 600; overflow-wrap: anywhere; } .read b.bad { color: var(--danger); } .read b .nb { display: block; font-size: inherit; color: inherit; }
.read .more { width: 12px; height: 12px; transition: transform .25s ease; } .read[aria-expanded="true"] .more { transform: rotate(180deg); }
.conn { margin-top: 16px; border-top: 1px solid var(--cut-d); box-shadow: inset 0 1px 0 var(--cut-l); padding-top: 18px; display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 250px), 1fr)); gap: 22px 32px; }
.card > .conn:first-child { margin: 0; border: 0; box-shadow: none; padding: 0; } .conn section { min-width: 0; } .conn h3 { display: flex; align-items: center; gap: 8px; margin: 0 0 4px; font: 650 var(--fs-m)/1.3 var(--font-display); } .conn h3 svg { width: 16px; height: 16px; color: var(--fg-3); }
.conn dl { display: grid; grid-template-columns: auto minmax(0, 1fr); gap: 0 14px; margin: 0; font-size: var(--fs-s); } .conn dt { padding: 5px 0; color: var(--fg-2); } .conn dd { margin: 0; padding: 5px 0; text-align: right; font-weight: 600; overflow-wrap: anywhere; user-select: text; }
.conn footer { grid-column: 1 / -1; border-top: 1px solid var(--cut-d); box-shadow: inset 0 1px 0 var(--cut-l); padding-top: 12px; } .conn footer p { margin: 8px 0 0; font-size: var(--fs-s); color: var(--fg-2); }
.unit .reads { grid-auto-flow: row; grid-template-columns: repeat(2, minmax(0, 1fr)); row-gap: 26px; margin: 0; border: 0; box-shadow: none; padding: 0; } .unit .read:nth-child(odd) { border-left: 0; box-shadow: none; padding-left: 0; } .unit .read b { font-size: var(--fs-l); }
.side { display: flex; flex-direction: column; gap: 18px; } .side .modes { margin-top: auto; }
.soc { display: grid; gap: 10px; width: 100%; border: 0; background: none; padding: 0; text-align: left; cursor: pointer; } .soc > span:first-child { display: flex; justify-content: space-between; align-items: baseline; color: var(--fg-2); font-size: var(--fs-s); } .soc .huge { font: 700 var(--fs-4xl)/1 var(--font-display); letter-spacing: -.03em; color: var(--fg); }
.soc small { font-size: var(--fs-s); color: var(--fg-2); }
.cells { display: grid; grid-template-columns: repeat(20, minmax(0, 1fr)); gap: 3px; height: 58px; padding: 8px; border-radius: 10px; background: var(--line); }
.cells i { border-radius: 3px; background: color-mix(in srgb, var(--fg-3) 16%, transparent); box-shadow: inset 1px 1px 2px var(--cut-d); transition: background-color 400ms ease; } .cells i.full { background: linear-gradient(145deg, color-mix(in srgb, var(--live) 86%, #fff), var(--live) 45%, color-mix(in srgb, var(--live) 88%, #000)); box-shadow: inset 1px 1px 0 #ffffff59, 1px 1px 2px #0003; } .cells.low i.full { background: var(--warm); } .cells i.next { background: var(--live); animation: cell 1.6s ease-in-out infinite alternate; } @keyframes cell { from { opacity: .2; } to { opacity: .85; } }
.facts { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 14px; align-items: start; } .nb { white-space: nowrap; } .fact { border: 0; background: none; padding: 0; text-align: left; cursor: pointer; } .fact .huge { display: block; font: 700 var(--fs-2xl)/1.2 var(--font-display); letter-spacing: -.02em; } .fact span { font-size: var(--fs-s); color: var(--fg-2); } .fact:disabled, .meter:disabled { cursor: default; }
.limits { display: grid; gap: 10px; } .limits.low { margin-top: auto; border-top: 1px solid var(--cut-d); box-shadow: inset 0 1px 0 var(--cut-l); padding-top: 14px; } .limits > div { display: flex; justify-content: space-between; align-items: baseline; gap: 10px; font-size: var(--fs-s); color: var(--fg-2); } .limits b { color: var(--fg); font-size: var(--fs-l); }
.note { margin-top: auto; display: grid; gap: 4px; justify-items: start; border-top: 1px solid var(--cut-d); box-shadow: inset 0 1px 0 var(--cut-l); padding-top: 14px; } .note p { margin: 0; font-size: var(--fs-s); color: var(--fg-2); }
.note.wrong { margin-top: 0; } .note.wrong p, .row small.bad { color: var(--danger); font-weight: 600; }
.empty { display: grid; gap: 8px; justify-items: start; padding: 28px; } .empty h2 { margin: 0; font: 700 var(--fs-xl)/1.2 var(--font-display); } .empty p { margin: 0 0 8px; color: var(--fg-2); }
.warn { display: flex; align-items: center; gap: 10px; margin-top: 10px; font-size: var(--fs-s); font-weight: 600; color: var(--danger); } .warn svg { flex: none; } .warn .link { margin-right: 16px; text-align: left; }
/* history */
.bar { display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 12px; }
.seg { display: flex; flex-wrap: wrap; gap: 4px; padding: 3px; border-radius: 12px; background: var(--line); } .seg button { border: 0; background: transparent; padding: 7px 12px; min-height: 34px; border-radius: 9px; font-size: var(--fs-s); cursor: pointer; color: var(--fg-2); }
.seg button[aria-pressed="true"] { background: var(--surface-solid); color: var(--fg); font-weight: 600; }
.legend { display: flex; flex-wrap: wrap; gap: 6px 20px; margin: 12px 0 4px; font-size: var(--fs-s); color: var(--fg-2); min-height: 22px; } .legend i { display: inline-block; width: 14px; height: 4px; border-radius: 2px; margin-right: 6px; vertical-align: middle; } .legend b { color: var(--fg); }
.plot { position: relative; min-height: 264px; display: grid; } .plot svg { display: block; width: 100%; touch-action: pan-y; } .plot text { font-size: 12px; fill: var(--fg-3); } .plot .grid { stroke: var(--line); } .plot .cur { stroke: var(--fg-3); stroke-dasharray: 3 3; } .plot p { align-self: center; justify-self: center; color: var(--fg-2); }
/* charging plan */
.plan { display: grid; gap: 14px; } .plan p { margin: 0; font-size: var(--fs-s); color: var(--fg-2); } .plan p.bad { color: var(--danger); font-weight: 600; } .plan form { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)) auto; gap: 14px; align-items: start; font-size: var(--fs-s); } .plan form .btn { min-height: 44px; margin-top: 26px; } .plan .sums { padding: 0; } .plan .foot { display: flex; flex-wrap: wrap; align-items: center; gap: 10px 20px; } .plan .foot .btn { margin-left: auto; }
.hours { display: flex; align-items: flex-end; gap: 3px; height: 96px; padding: 10px 10px 0; border-radius: 12px; background: var(--well); box-shadow: var(--pressed); } .hours i { flex: 1 1 0; min-width: 0; height: var(--h); border-radius: 3px 3px 0 0; background: color-mix(in srgb, var(--fg-3) 34%, transparent); } .hours i.use { background: var(--accent); } .hours i.guess:not(.use) { opacity: .45; }
.ticks { display: flex; gap: 3px; margin: -8px 0 0; padding: 0 10px; font-size: var(--fs-xs); color: var(--fg-3); } .ticks span { flex: 1 1 0; min-width: 0; white-space: nowrap; overflow: visible; }
.bill { margin: 0 0 16px; padding: 14px 0 0; border-top: 1px solid var(--cut-d); box-shadow: inset 0 1px 0 var(--cut-l); }
@container page (max-width: 700px) { .plan form { grid-template-columns: repeat(2, minmax(0, 1fr)); } .plan form .btn { justify-self: end; } }
/* settings */
.sets { display: grid; grid-template-columns: repeat(var(--n, 1), minmax(0, 1fr)); gap: 20px; align-items: start; } .sets > div { display: grid; gap: 20px; min-width: 0; }
.group { padding: 16px 20px 8px; } .group h2 { margin: 0 0 4px; font: 650 var(--fs-l)/1.3 var(--font-display); } .group h2 + .row { border-top: 0; box-shadow: none; } .group .hint { padding: 0 0 12px; } .seg .lamp { display: inline-block; margin-left: 8px; }
.lamp.ok { background: var(--ok-fill); } .lamp.mild { background: var(--amber); } .checkup .sum { display: flex; align-items: center; gap: 8px; margin: 0 0 6px; font-size: var(--fs-s); font-weight: 600; color: var(--fg-2); } .checkup .sum.bad { color: var(--danger); }
.checkup ul { list-style: none; margin: 0; padding: 0; } .checkup li { display: flex; gap: 12px; padding: 10px 0; border-top: 1px solid var(--cut-d); box-shadow: inset 0 1px 0 var(--cut-l); font-size: var(--fs-m); } .checkup li .lamp { margin-top: 7px; } .checkup li span { min-width: 0; } .checkup li b { display: block; font-weight: 600; } .checkup li small { display: block; font-size: var(--fs-s); line-height: 1.4; color: var(--fg-2); } .checkup li .link { display: block; min-height: 0; margin: 4px 0 0; padding: 4px 0; }
.checkup li.ok > span { display: flex; flex: 1; flex-wrap: wrap; justify-content: space-between; align-items: baseline; gap: 0 12px; }
.row.set { width: 100%; border-width: 1px 0 0; border-style: solid; border-color: var(--cut-d); background: none; text-align: left; cursor: pointer; flex-wrap: wrap; } .row.set > b { flex: 1; font-weight: 400; color: var(--fg-2); } .row.set > svg { flex: none; width: 16px; height: 16px; color: var(--fg-3); transition: transform 160ms ease; } .row.set[aria-expanded="true"] > svg { transform: rotate(180deg); } .row.set[aria-expanded="true"] > span { font-weight: 650; } .row.set > small { flex-basis: 100%; } .row.set:disabled { cursor: default; } .row.set:disabled > span { color: var(--fg-2); } .group h2 + .row.set { border-top: 0; }
.row { display: flex; align-items: center; justify-content: space-between; gap: 8px 16px; min-height: 50px; padding: 5px 0; border-top: 1px solid var(--cut-d); box-shadow: inset 0 1px 0 var(--cut-l); font-size: var(--fs-m); } .row:first-child { border-top: 0; box-shadow: none; } .row small { display: block; font-size: var(--fs-xs); color: var(--fg-3); } .row > span { min-width: 0; } .row > b { font-weight: 600; overflow-wrap: anywhere; text-align: right; } .row > .btn { flex: none; } .row.wrap { flex-wrap: wrap; }
.row.bare2 { border: 0; box-shadow: none; } .row select { appearance: none; -webkit-appearance: none; min-height: 40px; max-width: 60%; padding: 6px 34px 6px 14px; border-radius: 12px; font-size: var(--fs-s); font-weight: 600; text-overflow: ellipsis; border: 1px solid var(--line); background: var(--surface-solid); cursor: pointer; }
.btn { min-height: 40px; padding: 8px 16px; border-radius: 12px; border: 0; background: var(--line); font-size: var(--fs-s); font-weight: 600; cursor: pointer; transition: box-shadow 160ms ease, transform 160ms ease; } .btn.sure { background: var(--danger) !important; color: #fff !important; } :host([dark]) .btn.sure { background: #b93c3c !important; } .btn:disabled, .row select:disabled { opacity: .45; cursor: default; }
/* setting up Wi-Fi and the energy manager, inside the settings card */
.edit { display: grid; gap: 14px; padding: 2px 0 18px; font-size: var(--fs-s); } .edit form, .edit fieldset { display: grid; gap: 14px; min-width: 0; margin: 0; padding: 0; border: 0; } .edit p { margin: 0; color: var(--fg-2); overflow-wrap: anywhere; } .edit fieldset:disabled { opacity: .55; }
.f { display: grid; gap: 6px; min-width: 0; } .f > span { font-weight: 600; } .f small { font-size: var(--fs-xs); color: var(--fg-3); } .f small.bad, .edit p.bad { color: var(--danger); font-weight: 600; } .f small:empty { display: none; }
.f input, .f select { width: 100%; min-width: 0; min-height: 44px; padding: 8px 14px; border: 0; border-radius: 12px; font: 500 16px/1.3 var(--font); color: var(--fg); } .f input { -webkit-appearance: none; appearance: none; background: var(--well); box-shadow: var(--pressed); } .f input[aria-invalid="true"] { outline: 2px solid var(--danger); outline-offset: 1px; }
.f .seg { justify-self: start; } .pw { display: flex; gap: 10px; } .pw input { flex: 1; } .four { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 150px), 1fr)); gap: 14px; }
.acts { display: flex; flex-wrap: wrap; justify-content: flex-end; gap: 10px; } .acts .first { margin-right: auto; }
:host .btn.go { background: var(--accent); color: var(--on-accent); }
.ask { display: flex; gap: 12px; align-items: flex-start; } .ask svg { flex: none; margin-top: 1px; color: var(--warm); } .edit .ask p { color: var(--fg); }
.busy { display: flex; gap: 12px; align-items: center; min-height: 44px; } .busy i { flex: none; width: 18px; height: 18px; border-radius: 50%; border: 2px solid var(--cut-d); border-top-color: var(--accent); animation: turn .9s linear infinite; } @keyframes turn { to { transform: rotate(1turn); } }
.edit dl { display: grid; gap: 10px; margin: 0; } .edit dt { color: var(--fg-2); } .edit dd { margin: 2px 0 0; font-weight: 600; overflow-wrap: anywhere; user-select: text; } .ski { font: 600 var(--fs-m)/1.5 ui-monospace, SFMono-Regular, Menlo, Consolas, monospace; }
.flag { display: flex; align-items: center; justify-content: space-between; gap: 16px; } .flag b { display: block; font-weight: 600; } .flag small { font-size: var(--fs-xs); color: var(--fg-3); }
.sw { flex: none; width: 52px; height: 32px; padding: 4px; border: 0; border-radius: 10px; background: var(--well); box-shadow: var(--pressed); cursor: pointer; } .sw i { display: block; width: 22px; height: 24px; border-radius: 7px; background: var(--cap); box-shadow: var(--lift); transition: transform 180ms ease; } .sw[aria-checked="true"] { background: var(--accent); } .sw[aria-checked="true"] i { transform: translateX(22px); } .sw:disabled { opacity: .5; }
.log p { margin: 0; color: var(--fg-2); font-size: var(--fs-m); } .log > .link { margin-top: 10px; } .row.bare { min-height: 0; padding: 0; border: 0; box-shadow: none; } .row.bare select { max-width: 100%; } .sums { display: flex; flex-wrap: wrap; gap: 14px 40px; padding: 10px 0 16px; } .sums b { display: block; font: 700 var(--fs-2xl)/1.2 var(--font-display); } .sums span { font-size: var(--fs-s); color: var(--fg-2); } .reports { display: flex; flex-wrap: wrap; gap: 0 20px; margin: -6px 0 8px; }
.trips { list-style: none; margin: 0; padding: 0; font-size: var(--fs-m); } .trips li { display: grid; grid-template-columns: minmax(0, 1.3fr) minmax(0, 1fr) 84px 62px; align-items: center; gap: 4px 14px; min-height: 54px; padding: 7px 0; border-top: 1px solid var(--cut-d); box-shadow: inset 0 1px 0 var(--cut-l); } .trips.brief li { grid-template-columns: minmax(0, 1.3fr) minmax(0, 1fr) 84px; } .trips li:first-child { border-top: 0; box-shadow: none; } .trips small { display: block; font-size: var(--fs-xs); color: var(--fg-3); } .trips b { font-weight: 600; } .trips .who { overflow-wrap: anywhere; } .trips .much { text-align: right; } .trips .link { min-width: 64px; text-align: right; } .trips .link.sure { color: var(--danger); }
.diary .trips li { grid-template-columns: minmax(0, 1fr) minmax(0, 1.6fr); } .diary .trips small { overflow-wrap: anywhere; } .diary .trips .bad { color: var(--danger); }
.hist { display: grid; grid-template-columns: minmax(0, 1fr); gap: 20px; }
.car { display: contents; }
/* without phases the wallbox needs little room, the charging values get it */
@container page (min-width: 901px) { .top.slim { grid-template-columns: minmax(0, 2fr) minmax(0, 3fr); } .slim .unit { grid-template-columns: minmax(120px, 190px) minmax(0, 1fr); gap: 30px; padding-bottom: 0; } .slim .unit .reads { grid-template-columns: minmax(0, 1fr); row-gap: 14px; } .slim .unit .read { border-left: 0; box-shadow: none; padding-left: 0; }
  .slim .facts { grid-template-columns: repeat(auto-fit, minmax(110px, 1fr)); } .slim .car:not(:empty) { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 230px), 1fr)); gap: 14px 40px; align-items: center; margin-top: auto; border-top: 1px solid var(--cut-d); box-shadow: inset 0 1px 0 var(--cut-l); padding-top: 14px; } }
@container page (min-width: 901px) and (max-width: 1240px) { .slim .unit { grid-template-columns: 112px minmax(0, 1fr); gap: 20px; } }
/* alone in the row, the log has its sums beside the sessions; beside the chart it is as high as the chart and scrolls */
@container page (min-width: 900px) { .view > .log .split { display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 2fr); gap: 20px 40px; } .view > .log .sums.list { display: grid; gap: 0; padding: 4px 0 0; } .sums.list > div { display: flex; flex-direction: row-reverse; justify-content: space-between; align-items: center; min-height: 46px; border-top: 1px solid var(--cut-d); box-shadow: inset 0 1px 0 var(--cut-l); } .sums.list > div:first-child { border-top: 0; box-shadow: none; } }
@container page (min-width: 900px) { .view > .diary .split { display: block; } .diary .trips { columns: 2; column-gap: 40px; } .diary .trips li { break-inside: avoid; } .diary .trips li:first-child { border-top: 1px solid var(--cut-d); box-shadow: inset 0 1px 0 var(--cut-l); } }
@container page (min-width: 1092px) { .hist { grid-template-columns: minmax(0, 58fr) minmax(0, 42fr); } .hist > .log { display: flex; flex-direction: column; height: 0; min-height: 100%; } .hist > .log.tall { height: auto; } .hist .split { flex: 1; min-height: 0; display: flex; flex-direction: column; } .hist .trips { flex: 1; min-height: 0; overflow-y: auto; margin-right: -10px; padding-right: 10px; scrollbar-width: thin; } }
@media (max-width: 560px) { .sums { justify-content: space-between; gap: 14px 12px; } .trips li, .trips.brief li { grid-template-columns: minmax(0, 1fr) auto; } .trips .who:empty { display: none; } .trips .who { grid-column: 1; } .trips .much { grid-column: 2; grid-row: 1; } .trips .link, .trips li > i { grid-column: 2; } .diary .trips li { grid-template-columns: minmax(0, 2fr) minmax(0, 3fr); } .diary .trips li > span { grid-column: auto; } }
.say { font-size: var(--fs-xs); color: var(--fg-3); } .part { margin: 22px 0 4px; font-size: var(--fs-s); font-weight: 650; color: var(--fg-2); } .part:first-child { margin-top: 14px; } .part + .row { border-top: 0; box-shadow: none; }
.dips { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 230px), 1fr)); gap: 16px; } .dip { margin: 0; display: grid; gap: 8px; align-content: space-between; } .dip b { display: block; font-weight: 650; } .dip small { font-size: var(--fs-xs); color: var(--fg-3); }
.bank { display: flex; align-items: flex-start; gap: 12px; justify-self: start; padding: 12px 16px 8px; border-radius: 14px; background: var(--well); box-shadow: var(--pressed); } .bank em { font: 700 10px/16px var(--font); letter-spacing: .04em; color: var(--fg-3); }
.bank span { display: grid; justify-items: center; gap: 5px; font-size: var(--fs-xs); font-weight: 600; color: var(--fg-3); } .bank i { width: 20px; height: 38px; padding: 3px; border-radius: 6px; background: #2b333b; display: flex; align-items: flex-end; } .bank i::before { content: ""; width: 14px; height: 15px; border-radius: 3px; background: #aeb7c0; } .bank .on { color: var(--fg); } .bank .on i { align-items: flex-start; } .bank .on i::before { background: #fff; }
.edit .pairs { gap: 0; } .pairs div { display: flex; justify-content: space-between; gap: 16px; padding: 8px 0; border-top: 1px solid var(--cut-d); } .pairs div:first-child { border-top: 0; } .edit .pairs dd { margin: 0; text-align: right; }
.kinds { display: grid; gap: 14px; border-top: 1px solid var(--cut-d); box-shadow: inset 0 1px 0 var(--cut-l); padding-top: 4px; } .fold { display: flex; align-items: center; justify-content: space-between; gap: 12px; min-height: 48px; padding: 4px 0; border: 0; background: none; text-align: left; cursor: pointer; } .fold b { display: block; font-weight: 650; } .fold small { font-size: var(--fs-xs); color: var(--fg-2); } .fold svg { flex: none; transition: transform 160ms ease; } .fold[aria-expanded="true"] svg { transform: rotate(180deg); } .f > .btn { justify-self: start; }
.line { display: flex; justify-content: space-between; align-items: baseline; gap: 16px; width: 100%; min-height: 44px; padding: 0; border: 0; background: none; font-size: var(--fs-s); text-align: left; cursor: pointer; } .line > span:first-child { color: var(--fg-2); } .line > span:last-child { text-align: right; min-width: 0; overflow-wrap: anywhere; } .line b { font-size: var(--fs-m); } .line small { display: block; color: var(--fg-2); font-size: var(--fs-xs); }
div.line { min-height: 34px; align-items: center; cursor: default; } div.line b { font-size: inherit; } .edit .links { padding: 0; }
.modes { display: grid; gap: 8px; } .modes .seg button { flex: 1 1 auto; min-height: 40px; } .modes .seg button:disabled { opacity: .5; cursor: default; }
.picks { display: grid; gap: 10px; } .pick { display: grid; gap: 2px; min-height: 52px; padding: 9px 14px; border: 0; border-radius: 12px; background: var(--face-hi); box-shadow: var(--raised); text-align: left; cursor: pointer; overflow-wrap: anywhere; } .pick b { font-weight: 600; } .pick small { font-size: var(--fs-xs); color: var(--fg-3); } .pick[aria-pressed="true"] { box-shadow: var(--pressed); outline: 2px solid var(--accent); outline-offset: 0; }
.links { display: flex; flex-wrap: wrap; gap: 0 20px; padding: 8px 0; border-top: 1px solid var(--cut-d); box-shadow: inset 0 1px 0 var(--cut-l); }
.toast { position: fixed; z-index: 30; left: 50%; bottom: calc(20px + env(safe-area-inset-bottom, 0px)); transform: translateX(-50%); max-width: min(520px, calc(100vw - 32px)); padding: 12px 18px; border-radius: 16px; background: var(--surface-solid); font-size: var(--fs-s); font-weight: 600; box-shadow: 0 10px 30px rgba(0,0,0,.25); }
@container page (max-width: 1000px) { .main > .reads { grid-auto-flow: row; grid-template-columns: repeat(2, minmax(0, 1fr)); row-gap: 14px; } .main > .reads .read:nth-child(odd) { border-left: 0; box-shadow: none; padding-left: 0; } }
@container page (max-width: 900px) { .top { grid-template-columns: minmax(0, 1fr); } }
@media (max-width: 600px) {
  .page { padding-bottom: calc(110px + env(safe-area-inset-bottom, 0px)); }
  .tabs { position: fixed; z-index: 15; left: 50%; bottom: calc(14px + env(safe-area-inset-bottom, 0px)); transform: translateX(-50%); gap: 4px; padding: 5px; border-radius: 999px; background: var(--surface-solid); box-shadow: 0 8px 24px rgba(0,0,0,.18); }
  .tabs button { display: grid; justify-items: center; gap: 2px; min-width: 92px; padding: 7px 10px 6px; border-radius: 999px; font-size: var(--fs-xs); } .tabs svg { display: block; }
  .tiles { gap: 12px; } .tile { padding: 12px 18px; min-height: 72px; } .unit { grid-template-columns: 104px minmax(0, 1fr); gap: 18px; padding: 12px 0 4px; } .unit .reads { grid-template-columns: minmax(0, 1fr); row-gap: 8px; } .unit .read { border-left: 0; box-shadow: none; padding-left: 0; } .meter { grid-template-columns: 20px minmax(0, 1fr) 58px; gap: 8px; } .meter b { font-size: var(--fs-l); } .scale { margin: 0 66px 0 28px; } .toast { bottom: calc(98px + env(safe-area-inset-bottom, 0px)); }
}
@media (prefers-reduced-motion: reduce) { .dev .led.go, .cells i.next { animation: none; } .track.flow i::after { display: none; } .track i, .btn, .read .more { transition: none; } .busy i { animation-duration: 6s; } .sw i { transition: none; } }
/* ---------- Relief: everything is formed out of one surface, light from the top left ---------- */
:host {
  --bg: #e1e6ec; --s-lo: #b4bec9; --face-hi: #edf1f5; --face-lo: #d6dde4; --rim: #ffffffd0; --surface-solid: var(--face-hi);
  --face: linear-gradient(145deg, var(--face-hi), var(--face-lo)); --well: linear-gradient(145deg, var(--face-lo), var(--face-hi)); --sh-d: color-mix(in srgb, var(--s-lo) 85%, transparent); --sh-l: #ffffffcc;
  --cap: linear-gradient(#ffffff, #eef2f5); --cap-ink: var(--accent); --key-ink: #14202d; --lift: 1px 1px 1px #14202d1f, 2px 3px 5px #14202d2b, 5px 8px 14px #14202d2e; --sunk: inset 2px 2px 5px #14202d4d, inset -1px -1px 3px #ffffffcc;
  --cut-d: #14202d24; --cut-l: #ffffffa6; --carve: inset 2px 2px 4px #14202d52, inset -1px -1px 2px #ffffff80; --sheen: #ffffff8c;
  --pressed: inset 3px 3px 8px var(--s-lo), inset -3px -3px 7px var(--sh-l); --shadow: 10px 10px 24px var(--sh-d), -8px -8px 20px var(--sh-l), inset 1px 1px 0 var(--rim); --raised: 4px 4px 10px var(--sh-d), -4px -4px 9px var(--sh-l), inset 1px 1px 0 var(--rim);
}
:host([dark]) { --bg: #20272f; --s-lo: #0c1014; --face-hi: #2b343e; --face-lo: #181e24; --rim: #ffffff17; --sh-d: #0b0f13d9; --sh-l: #36414c80; --pressed: inset 3px 3px 8px #0a0d11, inset -2px -2px 6px #3a455080; --cap: linear-gradient(#dfe5ea, #c6ced6); --cap-ink: #0d5a43; --lift: 1px 1px 1px #0006, 3px 4px 7px #0007, 5px 8px 14px #0006; --sunk: inset 2px 2px 5px #0009, inset -1px -1px 3px #ffffff80; --cut-d: #00000073; --cut-l: #ffffff12; --carve: inset 2px 2px 4px #000000a6, inset -1px -1px 2px #ffffff24; --sheen: #ffffff12; }
:host([color="blue"]) { --accent: #0b53ae; } :host([color="amber"]) { --accent: #8a3a0c; } :host([color="rose"]) { --accent: #a01548; }
:host([dark][color="blue"]) { --accent: #6db0ff; --cap-ink: #0a4a9c; } :host([dark][color="amber"]) { --accent: #f59a62; --cap-ink: #7c340b; } :host([dark][color="rose"]) { --accent: #ff86a8; --cap-ink: #911341; }
:host .card { background: var(--face); transition: box-shadow 600ms ease; box-shadow: var(--shadow), var(--glow, 0 0 transparent); } :host .chip { background: var(--face); box-shadow: var(--raised); } :host :is(button.chip, a.chip, .tile):active { box-shadow: var(--pressed); }
:host :is(.tabs, .seg) { background: var(--well); box-shadow: var(--pressed); padding: 5px; border-radius: 17px; isolation: isolate; } :host :is(.tabs, .seg) button { border-radius: 12px; }
:host :is(.tabs, .seg) button { position: relative; } :host :is(.tabs button[aria-selected="true"], .seg button[aria-pressed="true"]) { background: none; color: var(--cap-ink); box-shadow: none; }
:host :is(.tabs button[aria-selected="true"], .seg button[aria-pressed="true"])::before { content: ""; position: absolute; inset: 0; z-index: -1; border-radius: inherit; background: var(--cap); box-shadow: var(--lift); } :host :is(.tabs, .seg) button:active::before { box-shadow: var(--sunk); }
/* the light follows the mouse over a card (--lx, --ly: -1 to 1, set on the page) */
.card { isolation: isolate; } .card::after { content: ""; position: absolute; inset: 0; z-index: -1; border-radius: inherit; pointer-events: none; opacity: 0; transition: opacity 260ms ease; background: radial-gradient(70% 70% at calc(50% + var(--lx, 0) * 50%) calc(50% + var(--ly, 0) * 50%), var(--sheen), transparent); }
@media (hover: hover) and (pointer: fine) and (prefers-reduced-motion: no-preference) { .card:hover::after { opacity: 1; } }
/* while charging, a card is lit softly from below */
:host .card.lit { --glow: 0 14px 34px -10px color-mix(in srgb, var(--live) 55%, transparent); background: radial-gradient(120% 90% at 50% 125%, color-mix(in srgb, var(--live) 34%, transparent), transparent 72%), var(--face); }
.roll { display: inline-block; clip-path: inset(0 -.08em); } .roll > span { display: inline-block; position: relative; } .roll > span::before { content: attr(data-o); position: absolute; left: 0; top: -100%; } .roll.down > span::before { top: 100%; }
:host .btn { background: var(--cap); color: var(--key-ink); box-shadow: var(--lift); } :host .btn:not(:disabled):active { box-shadow: var(--sunk); transform: scale(.96); }
:host :is(.row, .f) select { appearance: none; -webkit-appearance: none; padding-right: 34px; background: var(--face-hi) url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='12' height='12' fill='none' stroke='%237c8894' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M2.5 4.500 6 8l3.500-3.500'/%3E%3C/svg%3E") no-repeat right 12px center; border-color: transparent; box-shadow: var(--raised); } :host .plot { padding: 12px; border-radius: 16px; background: var(--well); box-shadow: var(--pressed); }
:host .cells { background: var(--well); box-shadow: var(--pressed); } :host .track { background: var(--well); }
@media (max-width: 600px) { :host .tabs { border-radius: 999px; background: var(--face); box-shadow: var(--shadow); } :host .tabs button { border-radius: 999px; } }
`;

const WIDE = 1060;  // from here on the chart and the log stand side by side, as in the styles
const BUILD = new URL(import.meta.url).searchParams.get("v");  // the script that is running
let resume = null;  // Home Assistant starts the page anew when linked sensors change: the wallbox to go on with

class OpenWallboxPanel extends HTMLElement {
  constructor() {
    super();
    this._tab = "home"; this._range = "h24"; this._hist = null; this._had = new Set(); this._want = null; this._sure = null; this._look = { color: "green" };
    const root = this.attachShadow({ mode: "open" });
    root.innerHTML = `<style>${STYLE}</style><div class="page"></div><div class="toast" role="status" hidden></div>`;
    this._page = root.querySelector(".page"); this._toastEl = root.querySelector(".toast");
    this._ctrl = {}; this._logs = {}; this._diaries = {}; this._notes = {}; this._asked = new Set(); this._month = "";
    root.addEventListener("click", e => this._click(e));
    root.addEventListener("change", e => this._change(e));
    root.addEventListener("submit", e => { e.preventDefault(); this._submit(e.target); });
    root.addEventListener("pointermove", e => { this._hover(e); this._light(e); }); root.addEventListener("pointerdown", e => this._hover(e));
    root.addEventListener("pointerout", e => { if (this._at != null && !(e.relatedTarget && e.relatedTarget.closest && e.relatedTarget.closest(".plot"))) { this._at = null; this._render(); } });
  }
  set panel(p) { this._config = (p && p.config) || {}; this._render(); }
  // After an update Home Assistant hands over the new configuration, but the browser keeps the old script until the page
  // is loaded again. The page only says so; the user decides when.
  get _outdated() { const build = this._config.build; return !!BUILD && !!build && build !== BUILD; }
  _reload() { location.reload(); }
  set narrow(n) { this._narrow = n; this._render(); }
  set hass(h) { const first = !this._hass; this._hass = h; if (first) this._loadLook(); this._render(); }
  connectedCallback() {
    this._sel = new URLSearchParams(location.search).get("box") || this._sel;  // opened from a dashboard card
    if (resume && Date.now() - resume.at < 10000) { this._sel = resume.id; this._saved = true; } resume = null;
    this._size = new ResizeObserver(() => { const w = this.clientWidth; if (w !== this._w) { this._w = w; this._render(); } });
    this._size.observe(this);
    this._timer = setInterval(() => { if (this._tab === "history") this._load(true); }, 300000);
    this._pulse = setInterval(() => { const b = this._box, c = b && this._ctrl[b.id]; if (!document.hidden && this._tab === "home" && b && (b.own || (c && c.plan && c.plan.plan))) this._loadCtrl(b, true); }, 10000);
  }
  disconnectedCallback() { if (this._sheet) { this._sheet.remove(); this._sheet = null; } this._size.disconnect(); clearInterval(this._timer); clearInterval(this._pulse); clearTimeout(this._sureTimer); }

  get t() { return TEXT[(this._hass.language || "en").startsWith("de") ? "de" : "en"]; }
  num(v, d = 1) { return Number(v).toLocaleString(this._hass.language, { minimumFractionDigits: d, maximumFractionDigits: d }); }

  // ---------- data ----------
  // One wallbox per device of this integration: its entities by translation key, and the linked sensors of its entry.
  _boxes() {
    const h = this._hass, linked = (this._config || {}).boxes || {}, boxes = new Map();
    for (const e of Object.values(h.entities || {})) {
      if (e.platform !== DOMAIN || !e.device_id) continue;
      const dev = (h.devices || {})[e.device_id]; if (!dev) continue;
      if (!boxes.has(dev.id)) {
        const entry = (dev.config_entries || []).find(id => id in linked);
        boxes.set(dev.id, { id: dev.id, name: dev.name_by_user || dev.name || "Wallbox", url: /^https?:\/\//.test(dev.configuration_url || "") ? dev.configuration_url : "", entry, ids: {}, links: linked[entry] || {} });
      }
      boxes.get(dev.id).ids[e.translation_key] = e.entity_id;
    }
    const all = [...boxes.values()].map(b => this._read(b)); for (const b of all) b.twin = all.find(o => o !== b && b.links.charge_power && o.links.charge_power === b.links.charge_power);
    return all.sort((a, b) => a.name.localeCompare(b.name, h.language, { numeric: true }));
  }
  _read(b) {
    const states = this._hass.states, st = id => (id ? states[id] : undefined);
    const val = id => { const s = st(id); const v = s ? parseFloat(s.state) : NaN; return Number.isFinite(v) ? v : null; };
    b.st = key => st(b.ids[key]); b.val = key => val(b.ids[key]);
    // OpenWallbox's own connection: EVCC does not know this wallbox any more. A meter of its own knows better than the wallbox.
    b.saved = b.links; b.own = !!b.links.own_manager; if (b.own) b.links = Object.fromEntries(Object.entries(b.links).filter(([k, id]) => !LINKS.includes(k) || !this._isEvcc(id)));
    const ctl = b.own && (this._ctrl[b.id] || {}).manager, live = b.own && !b.links.charge_power ? (ctl && ctl.on && ctl.connected ? ctl : {}) : null;
    b.online = Object.entries(b.ids).some(([key, id]) => key !== "reachable" && st(id) && st(id).state !== "unavailable");  // the sensor "reachable" always has a state, everything else tells whether the wallbox answers
    b.misfit = LINKS.filter(k => st(b.links[k]) && !this._fits(k, st(b.links[k])));  // e.g. a sensor in kWh linked as state of charge
    const link = k => b.misfit.includes(k) ? null : val(b.links[k]);
    const p = st(b.links.charge_power), unit = p && p.attributes.unit_of_measurement, w = link("charge_power");
    b.power = w === null ? null : w * ({ kW: 1000, MW: 1e6 }[unit] || 1);
    b.blind = !!live && !live.measured; if (live) b.power = b.blind ? null : live.power ?? (live.plugged === false || live.charging === false ? 0 : null);  // without a meter the wallbox only repeats the limit
    b.soc = link("vehicle_soc") || (this._isEvcc(b.links.vehicle_soc) ? null : link("vehicle_soc"));  // EVCC says 0 if it does not know
    b.energy = link("session_energy") === null ? null : st(b.links.session_energy);
    b.total = !!b.energy && this._counter(b.links.session_energy);
    b.linked = LINKS.some(k => b.links[k]);
    // Current per phase: from linked sensors once they gave a value, else from measuring coils. Without coils the wallbox reports idle values.
    const cur = CURRENTS.map(k => b.misfit.includes(k) ? "" : b.links[k] || ""); if (cur.some(id => val(id) !== null)) this._had.add(cur.join());
    b.byLink = this._had.has(cur.join());
    b.meters = b.byLink ? cur : b.links.ct_coils && PHASES.some(k => b.ids[k]) ? PHASES.map(k => b.ids[k] || "") : null;
    b.vals = live && !b.blind && !b.byLink ? [0, 1, 2].map(i => (live.currents || [])[i] ?? null) : null;
    b.sum = link("total_energy") === null ? null : st(b.links.total_energy);
    b.amps = link("charge_current"); b.active = link("active_phases") || null;
    b.charging = b.power !== null && b.power > CHARGING_W;
    // A car EVCC does not know. Its state of charge is then unknown too, and reported as 0.
    const plug = st(b.links.vehicle_connected), car = st(b.links.vehicle), nobody = !!car && !b.misfit.includes("vehicle") && NOBODY.has(car.state.toLowerCase());
    b.plugged = plug && !DEAD.has(plug.state) ? plug.state === "on" : live && typeof live.plugged === "boolean" ? live.plugged : b.charging; b.guest = nobody && b.plugged; if (nobody && !b.soc) b.soc = null; b.away = nobody && b.soc === null;
    b.say = b.blind && live.connected ? (live.plugged === false ? "unplugged" : !live.plugged ? "" : live.stopped ? "ownHeld" : "ownMay") : "";
    b.max = b.val("max_current_3p") ?? b.val("max_current_1p");
    const load = b.st("load_management"), la = (load && load.attributes) || {}, hems = b.st("eebus");
    b.alerts = !load || DEAD.has(load.state) ? [] : load.state === "invalid" ? ["invalid"] : [/1/.test((la.dip_group_a || "").slice(0, 4)) && hems && !DEAD.has(hems.state) && hems.state !== "not_paired" && "both", la.rated_current < la.building_limit && "rated"].filter(Boolean);
    return b;
  }
  _isEvcc(id) { return ((this._hass.entities || {})[id] || {}).platform === EVCC; }
  _fits(key, s) {
    const unit = s.attributes.unit_of_measurement, v = parseFloat(s.state);
    return (!unit || KINDS[key].units.includes(unit)) && !(key === "vehicle_soc" && (v < 0 || v > 100)) && !(key === "active_phases" && ![0, 1, 2, 3].includes(v) && !Number.isNaN(v));
  }
  // whether to offer it in the form; where a unit cannot tell, only what looks right, and of a source's many only the one meant
  _offers(key, id) {
    const s = this._hass.states[id], a = s.attributes, r = (this._hass.entities || {})[id] || {}, { dom, units } = KINDS[key], kind = id.split(".")[0];
    if (!dom.includes(kind) || !(this._fits(key, s) || DEAD.has(s.state))) return false;
    if (units.length) return units.includes(a.unit_of_measurement);
    if (SOURCES.includes(r.platform)) return gives(r.platform, key).includes(r.translation_key);
    return key === "active_phases" ? /^[0-3](\.0+)?$/.test(s.state) : key === "vehicle_connected" ? PLUGS.includes(a.device_class) : kind !== "sensor" || (!a.device_class && !a.unit_of_measurement && !DEAD.has(s.state) && Number.isNaN(parseFloat(s.state)));
  }
  // counts everything ever charged instead of one session
  _counter(id) {
    const s = this._hass.states[id], e = (this._hass.entities || {})[id], v = s ? parseFloat(s.state) * ({ Wh: 0.001, MWh: 1000 }[s.attributes.unit_of_measurement] || 1) : NaN;
    return (!!e && SOURCES.includes(e.platform) && gives(e.platform, "total_energy").includes(e.translation_key)) || v > SESSION_MAX;
  }
  _text(s) { return !s || DEAD.has(s.state) ? "–" : this._hass.formatEntityState ? this._hass.formatEntityState(s) : s.state; }
  _energy(s) { const v = parseFloat(s.state) * ({ Wh: 0.001, MWh: 1000 }[s.attributes.unit_of_measurement] || 1); return `${this.num(v, v >= 100 ? 0 : 1)} kWh`; }
  _car(s) { return !s || DEAD.has(s.state) ? "–" : NOBODY.has(s.state.toLowerCase()) ? this.t.noCar : (s.attributes.vehicle && s.attributes.vehicle.name) || this._text(s); }
  _value(k, id) {
    const t = this.t, s = this._hass.states[id], v = s ? parseFloat(s.state) : NaN; if (k === "vehicle") return this._car(s); if (!s || DEAD.has(s.state)) return "–";
    return k === "vehicle_connected" ? (s.state === "on" ? t.yes : t.no) : k === "charge_mode" ? t.modes[s.state] || this._text(s) : Number.isNaN(v) ? this._text(s)
      : k.endsWith("_energy") ? this._energy(s) : /current/.test(k) ? this._amp(v) : k === "active_phases" && v ? t.phasesOf(v) : this._text(s);
  }
  _names() { const t = this.t; return { charge_power: t.power, vehicle_soc: t.soc, session_energy: t.session, ...t.valueNames }; }
  _misfit(k, id) {  // names the sensor, so it is clear which one to replace
    const s = this._hass.states[id]; return `${this.t.misfit[k] || this.t.misfitAny(this._names()[k])}${s ? ` ${this.t.misfitIs(s.attributes.friendly_name || id, this._text(s))}` : ""}`;
  }
  _amp(v) { return v === null ? "–" : `${this.num(v, 1)} A`; }

  // ---------- look ----------
  async _loadLook() {
    try { this._setLook(JSON.parse(localStorage.getItem(LOOK_KEY)) || {}); } catch (_) { /* no storage */ }
    try { const r = await this._hass.callWS({ type: "frontend/get_user_data", key: LOOK_KEY }); if (r && r.value) this._setLook(r.value); } catch (_) { /* keep the default */ }
    this._render();
  }
  _setLook(v) {
    if (COLORS.includes(v.color)) this._look.color = v.color;
  }
  _saveLook(v) {
    this._setLook(v); this._render();
    try { localStorage.setItem(LOOK_KEY, JSON.stringify(this._look)); } catch (_) { /* no storage */ }
    this._hass.callWS({ type: "frontend/set_user_data", key: LOOK_KEY, value: { ...this._look } }).catch(err => this._toast(this._why(err)));
  }

  // ---------- actions ----------
  _why(err) { return `${this.t.failed}${err && err.message ? `: ${err.message}` : ""}`; }
  _toast(text) {
    this._toastEl.textContent = text; this._toastEl.hidden = false;
    clearTimeout(this._toastTimer); this._toastTimer = setTimeout(() => { this._toastEl.hidden = true; }, 6000);
  }
  // shown at once; the entity follows when EVCC has answered
  async _setMode(id, option) {
    const want = this._want = { id, option }; this._render();
    const ok = await this._call(id.split(".")[0], "select_option", { entity_id: id, option });
    setTimeout(() => { if (this._want === want) { this._want = null; this._render(); } }, ok ? 8000 : 0);
  }
  _more(entityId) { this.dispatchEvent(new CustomEvent("hass-more-info", { detail: { entityId }, bubbles: true, composed: true })); }
  _go(path) { history.pushState(null, "", path); window.dispatchEvent(new CustomEvent("location-changed", { detail: { replace: false } })); }
  async _call(domain, service, data) {
    try { await this._hass.callService(domain, service, data, undefined, false); return true; } catch (err) { this._toast(this._why(err)); return false; }
  }
  async _click(e) {
    const a = e.target.closest("a[href^='/']");
    if (a) { if (e.metaKey || e.ctrlKey || e.shiftKey) return; e.preventDefault(); this._go(a.getAttribute("href")); return; }
    const b = e.target.closest("[data-tab],[data-box],[data-more],[data-range],[data-color],[data-reboot],[data-diag],[data-conn],[data-menu],[data-set],[data-mode],[data-pick],[data-point],[data-group],[data-option],[data-do],[data-flag],[data-drop],[data-report],[data-older],[data-reload],[data-act]"); if (!b) return;
    const d = b.dataset;
    if ("menu" in d) this.dispatchEvent(new CustomEvent("hass-toggle-menu", { bubbles: true, composed: true }));
    else if ("reload" in d) this._reload();
    else if (d.tab) this._glide(b, () => { this._tab = d.tab; this._at = null; this._render(); this._load(); });
    else if (d.box) this._glide(b, () => { this._sel = d.box; this._at = null; if (this._edit && !this._edit.busy) this._edit = null; this._render(); this._load(); });
    else if (d.more) this._more(d.more);
    else if (d.range) this._glide(b, () => { this._range = d.range; this._at = null; this._render(); this._load(); });
    else if (d.color) this._glide(b, () => this._saveLook({ color: d.color }));
    else if ("conn" in d) { this._conn = !this._conn; this._render(); }
    else if (d.diag) this._diagnostics(d.diag);
    else if (d.set) this._open(d.set, b.closest("[data-box-id]").dataset.boxId, "go" in d);
    else if (d.act) this._act(d.act, b);
    else if (d.mode) this._glide(b, () => { this._edit.mode = d.mode; this._render(); });
    else if (d.point) { this._take(this._edit.points.find(p => p.dev === d.point)); this._render(); }
    else if (d.group) { const o = this._edit.open; if (!o.delete(d.group)) o.add(d.group); this._render(); }
    else if (d.option) this._glide(b, () => this._setMode(d.on, d.option));
    else if (d.pick) { this._edit.pick = d.pick; this._edit.fail = ""; this._render(); }
    else if (d.do) this._do(d.do);
    else if (d.flag) { const i = this._edit.info; i[d.flag] = !i[d.flag]; this._render(); }
    else if ("older" in d) { this._older = !this._older; this._render(); }
    else if (d.drop) this._drop(+d.drop);
    else if (d.report) this._report(d.report);
    else if (d.reboot) {  // asks once, inline: a second tap within 4 s does it
      clearTimeout(this._sureTimer);
      if (this._sure !== d.reboot) { this._sure = d.reboot; this._sureTimer = setTimeout(() => { this._sure = null; this._render(); }, 4000); this._render(); return; }
      this._sure = null; this._render();
      if (await this._call("button", "press", { entity_id: d.reboot })) this._toast(this.t.rebooted);
    }
  }
  _mayDiagnose() { const h = this._hass; return h.user && h.user.is_admin && h.config && (h.config.components || []).includes("diagnostics"); }
  // Home Assistant's own diagnostics download of this wallbox's config entry. Its menu hides it while the setup has failed.
  async _diagnostics(entry) {
    try {
      const { path } = await this._hass.callWS({ type: "auth/sign_path", path: `/api/diagnostics/config_entry/${entry}` });
      const a = document.createElement("a"); a.href = path; a.download = ""; a.target = "_blank"; a.rel = "noopener";
      document.body.append(a); a.click(); a.remove();
    } catch (err) { this._toast(this._why(err)); }
  }
  async _change(e) {
    if (e.target.matches("select[data-net]")) { this._edit.ssid = e.target.value; this._render(); return; }
    if (e.target.matches("select[data-to]")) { this._edit.info.to = e.target.value; this._edit.said = ""; this._render(); return; }
    if (e.target.matches("select[data-amps]")) { this._send("manager/limit", { amps: e.target.value === "" ? null : +e.target.value }); return; }
    if (e.target.matches("select[data-car]")) { this._bill.vehicle = e.target.value; this._render(); return; }
    if (e.target.matches("select[data-month]")) { this._month = e.target.value; this._render(); return; }
    if (e.target.matches("select[data-link]")) { const k = e.target.dataset.link, x = this._edit; x.sel[k] = e.target.value; x.wrong = x.wrong.filter(w => w !== k); if (x.errors) delete x.errors[k]; this._render(); return; }
    const s = e.target.closest("select[data-entity]"); if (!s) return;
    await this._call(s.dataset.entity.split(".")[0], "select_option", { entity_id: s.dataset.entity, option: s.value });
    this._render();  // a failed choice goes back to what the wallbox reports
  }

  // ---------- setting up Wi-Fi and the energy manager ----------
  // One is open at a time. What is typed stays in the fields only: the password is never kept here or drawn into the page.
  _admin() { return !!(this._hass.user && this._hass.user.is_admin); }
  _open(kind, id, go) {
    const box = this._boxes().find(b => b.id === id), e = this._edit; if (!box || (e && e.busy)) { if (go) this._reveal(); return; }
    if (e && e.kind === kind && e.id === id && !go) { this._edit = null; this._render(); return; }
    this._edit = { kind, id, entry: box.entry };
    this._sel = id; if (go) { this._tab = "settings"; this._reveal(); }
    if (kind === "values") this._values(box); else if (kind === "wifi") this._scan(); else if (kind === "eebus") this._pairing(); else if (kind === "notify") this._fetch("notify"); else if (kind === "price") this._fetch("tariff"); else if (kind === "password") this._render(); else if (kind === "restart") { const on = (this._diaries[id] || {}).auto_restart === "on"; this._edit.info = { on, own: on }; this._render(); }
    else { const e = this._edit, a = (box.st("lan") || { attributes: {} }).attributes; e.host = box.url.replace(/^https?:\/\//, "").replace(/\/.*$/, ""); if (kind === "lan") { e.mode = a.ipv4_mode === "static" ? "static" : "dhcp"; e.ip = { subnet_mask: "255.255.255.0", ...Object.fromEntries(IP_FIELDS.filter(k => a[k]).map(k => [k, a[k]])) }; } this._render(); }
  }
  // The sensors to choose from are read once: a house may have hundreds, and the page is drawn again with every change.
  _values(box) {
    const e = this._edit, h = this._hass, reg = h.entities || {}, name = id => h.states[id].attributes.friendly_name || id;
    const from = id => { const p = (reg[id] || {}).platform; return SOURCES.includes(p) ? p : ""; }, own = id => (reg[id] || {}).platform === DOMAIN;
    const all = Object.keys(h.states).filter(id => /^(sensor|binary_sensor|select|input_select)\./.test(id) && !own(id)), seen = {};
    e.lists = {};
    for (const k of LINKS) {
      const fit = all.filter(id => this._offers(k, id));
      const link = box.saved[k], good = link && !box.misfit.includes(k); if (good && !fit.includes(link)) fit.push(link);  // e.g. one without a unit, or gone for the moment
      const label = id => h.states[id] ? name(id) : id; for (const id of fit) seen[label(id)] = (seen[label(id)] || new Set()).add(id);
      fit.sort((a, b) => label(a).localeCompare(label(b), h.language, { numeric: true }));
      const option = id => `<option value="${esc(id)}">${esc(label(id))}${seen[label(id)].size > 1 ? ` (${esc(id)})` : ""}</option>`, group = (title, ids) => ids.length ? `<optgroup label="${esc(title)}">${ids.map(option).join("")}</optgroup>` : "";
      e.lists[k] = `<option value="">${this.t.nothing}</option>${SOURCES.map(s => group(this.t.sources[s].list, fit.filter(id => from(id) === s))).join("")}${group(this.t.otherSensors, fit.filter(id => !from(id)))}`;
    }
    const points = {};  // a charging point of EVCC, or a wallbox in the Elli cloud, is a device with these sensors
    for (const id of all) { const r = reg[id]; if (from(id) && r.device_id) for (const k of LINKS) { const rank = gives(from(id), k).indexOf(r.translation_key); if (rank < 0 || !this._fits(k, h.states[id])) continue; const p = points[r.device_id] = points[r.device_id] || { src: from(id), rank: {} }; if (!(p.rank[k] <= rank)) { p[k] = id; p.rank[k] = rank; } } }
    e.points = Object.entries(points).filter(([, p]) => p.charge_power).map(([dev, p]) => { const d = (h.devices || {})[dev] || {}; return { dev, src: p.src, name: d.name_by_user || d.name || (p.src === EVCC ? "EVCC" : "Elli"), ...Object.fromEntries(LINKS.map(k => [k, p[k] || ""])) }; }).sort((a, b) => SOURCES.indexOf(a.src) - SOURCES.indexOf(b.src) || a.name.localeCompare(b.name, h.language, { numeric: true }));
    e.sel = Object.fromEntries(LINKS.map(k => [k, box.misfit.includes(k) ? "" : box.saved[k] || ""])); e.wrong = box.misfit; e.old = box.saved;
    // Which charging point it is: the only one, or the only one that has the name of the wallbox. It is saved only by a tap.
    // The Elli cloud is only suggested without EVCC, which knows more and does not need the internet.
    const low = x => x.toLowerCase(), others = this._boxes().filter(b => b.id !== box.id);
    for (const p of e.points) p.taken = (others.find(b => b.links.charge_power === p.charge_power) || {}).name;
    const some = e.points.filter(p => p.src === e.points[0].src), named = some.filter(p => !p.taken && low(p.name).includes(low(box.name)));
    const sure = some.length === 1 && this._boxes().length === 1 ? some[0] : named.length === 1 ? named[0] : null;
    const linked = LINKS.some(k => box.saved[k]); if (!linked && sure) this._take(sure);
    e.linked = linked; e.free = !e.points.length || (linked && !this._point());  // each value on its own, instead of what the charging point has
    e.open = new Set(e.points.length ? ["charge"] : ["charge", "current"]);
    for (const [g, keys] of Object.entries(GROUPS)) if (keys.some(k => e.wrong.includes(k))) e.open.add(g).add("rest");
    // A link that does not fit is replaced by what the same charging point has for it, saved only by a tap.
    const same = e.points.find(p => p.charge_power === box.saved.charge_power) || sure;
    if (same) { for (const k of e.wrong) e.sel[k] = same[k]; e.wrong = e.wrong.filter(k => !e.sel[k]); e.free = !this._point(); }
    this._render(); if (e.points.length) this._disabled(e);
  }
  // EVCC's integration creates the sensors for the current per phase disabled. Only the registry knows them then.
  async _disabled(e) {
    let list; try { list = await this._hass.callWS({ type: "config/entity_registry/list" }); } catch (_) { return; }
    if (this._edit !== e || !Array.isArray(list)) return;
    for (const r of list) {
      const p = r.platform === EVCC && (!r.disabled_by || r.disabled_by === "integration") && e.points.find(x => x.dev === r.device_id), k = p && CURRENTS.find(c => KINDS[c].evcc.includes(r.translation_key));
      if (k && !r.disabled_by) p[k] = p[k] || r.entity_id;  // just enabled, EVCC is not loaded again yet
      else if (k) (p.off = p.off || {})[k] = { id: r.entity_id, name: r.name || r.original_name || r.entity_id };
    }
    this._render();
  }
  async _enable() {
    const e = this._edit, p = this._point(); if (!p || !p.off) return;
    e.busy = this.t.saving; e.fail = ""; this._render();
    try {
      for (const [k, o] of Object.entries(p.off)) {
        await this._hass.callWS({ type: "config/entity_registry/update", entity_id: o.id, disabled_by: null });
        e.lists[k] += `<option value="${esc(o.id)}">${esc(p.name)} ${esc(o.name)}</option>`; p[k] = e.sel[k] = o.id; delete p.off[k];
      }
      p.off = null; e.waits = true;
    } catch (err) { e.fail = this._why(err); }
    e.busy = ""; this._render();
  }
  // Whether the source has this value now. One just enabled has no state yet, and while the source is not reachable nothing is missing.
  _live(p, k) { const st = id => (this._hass.states[id] || {}).state; return !!p[k] && (!DEAD.has(st(p[k])) || DEAD.has(st(p.charge_power))); }
  // the charging point the choice comes from: its power, and no value left out that it has
  _point() { const { sel, points } = this._edit; return points.find(p => p.charge_power === sel.charge_power && LINKS.every(k => sel[k] || !this._live(p, k))); }
  _take(point) {  // a sensor of your own stays where the charging point has nothing
    const e = this._edit, own = id => id && !SOURCES.includes(((this._hass.entities || {})[id] || {}).platform);
    for (const k of LINKS) if (!own(e.sel[k]) || this._live(point, k)) e.sel[k] = point[k];
    e.wrong = []; e.errors = {}; e.waits = false; e.free = false; e.sure = false; if (e.open) e.open.delete("rest");
  }
  async _saveValues(sel = this._edit.sel) {
    const e = this._edit; resume = { id: e.id, at: Date.now() };
    const r = await this._ask("link", this.t.saving, Object.fromEntries(LINKS.map(k => [k, sel[k] || null]))); if (!r) { resume = null; return; }
    e.errors = r.errors; for (const [g, keys] of Object.entries(GROUPS)) if (keys.some(k => r.errors[k])) e.open.add(g);
    if (Object.keys(r.errors).length) { resume = null; e.free = true; } else { this._edit = null; this._tab = "home"; this._sel = e.id; this._saved = true; }  // shows the result
    this._render();
  }
  _reveal() { this._tab = "settings"; this._render(); const el = this.shadowRoot.querySelector(".edit"); if (el) el.parentElement.scrollIntoView({ block: "start", behavior: calm.matches ? "auto" : "smooth" }); }
  // Sends a command for the open wallbox. Shows `busy` meanwhile and the reason if it fails; null then, or if the user has moved on.
  async _ask(command, busy, data = {}) {
    const e = this._edit; e.busy = busy; e.fail = ""; this._render();
    let r = null;
    try { r = await this._hass.callWS({ type: `${DOMAIN}/${command}`, entry_id: e.entry, ...data }); }
    catch (err) { e.fail = (command.startsWith("manager/") && this.t.ownErr[err && err.code]) || this.t.err[err && err.code] || this._why(err); }
    e.busy = ""; if (this._edit !== e) return null;
    this._render(); return r;
  }
  async _scan() {
    const e = this._edit, r = await this._ask("wifi/scan", this.t.scanning); if (this._edit !== e) return;
    const list = (r && r.networks) || [], names = list.map(n => n.ssid), ip = (r && r.ip) || {};
    if (!e.nets) { e.mode = ip.ipv4_mode === "static" ? "static" : "dhcp"; e.ip = { subnet_mask: "255.255.255.0", ...Object.fromEntries(IP_FIELDS.filter(k => ip[k]).map(k => [k, ip[k]])) }; e.ssid = r && r.current && names.includes(r.current) ? r.current : names[0] || ""; }
    e.nets = list; if (e.ssid && !names.includes(e.ssid)) e.ssid = names[0] || "";
    this._render();
  }
  _submit(form) { if (form.dataset.form) { this[form.dataset.form](form); return; } const e = this._edit; if (e && !e.busy) ({ wifi: () => this._wifiSubmit(form), lan: () => this._lanSubmit(form), load: () => this._coilsSubmit(form), password: () => this._passwordSubmit(form), price: () => this._priceSubmit(form) })[e.kind](); }
  // First the check, which sends nothing to the wallbox, then the question, then the change.
  async _twoSteps(command, busy, data) {
    const e = this._edit, sure = e.sure; if (sure) e.sent = true;
    const r = await this._ask(command, sure ? busy : " ", sure ? data : { ...data, check: true });
    if (this._edit !== e) return;
    e.sent = false; e.errors = (r && r.errors) || {}; e.sure = !sure && !!r && !Object.keys(e.errors).length;
    if (r && r.outcome) e.out = r;
    this._render();
    const at = this.shadowRoot.querySelector(e.sure ? ".edit form .acts button:last-child" : '.edit [aria-invalid="true"]'); if (at) at.focus();
  }
  async _passwordSubmit(form) {
    const e = this._edit, t = this.t, v = form.elements.new_password.value, bad = v.length < 8 || v.length > 254 ? { new_password: "short_password" } : form.elements.repeat.value !== v ? { repeat: "unequal" } : null;
    e.fail = "";
    if (bad || !e.sure) { e.errors = bad || {}; e.sure = !bad; this._render(); const at = this.shadowRoot.querySelector(bad ? '.edit [aria-invalid="true"]' : ".edit form .acts button:last-child"); if (at) at.focus(); return; }
    e.sent = true; const r = await this._ask("password", t.passwordBusy, { new_password: v }); if (this._edit !== e) return;
    e.sent = false; e.sure = false; e.errors = (r && r.errors) || {}; if (r && r.outcome) e.note = t.passwordDone; this._render();
  }
  async _priceSubmit(form) {
    const e = this._edit, raw = form.elements.price.value.trim(), v = raw === "" ? null : /^\d{1,3}([.,]\d{1,5})?$/.test(raw) ? +raw.replace(",", ".") : NaN;
    e.errors = v !== null && !(v <= 100) ? { price: "bad_price" } : {}; if (e.errors.price) { this._render(); return; }
    const pick = form.elements.tariff, r = pick && pick.value !== e.info.tariff ? await this._ask("tariff/save", this.t.saving, { tariff: pick.value }) : {}; if (!r || this._edit !== e) return;
    if (r.error) { e.fail = this.t.err[r.error]; this._render(); return; }
    if (await this._ask("log/price", this.t.saving, { price: v })) { this._ctrl = {}; this._edit = null; this._logs = {}; this._toast(this.t.saved); this._render(); }
  }
  async _fetch(command) { const e = this._edit, r = await this._ask(command, this.t.notifyLoad); if (r) { e.info = r; this._render(); } }
  _lanSubmit(form) {
    const e = this._edit;
    this._twoSteps("lan/connect", this.t.lanBusy, { ipv4_mode: e.mode, ...(e.mode === "static" ? { ipv4_setting: Object.fromEntries(IP_FIELDS.map(k => [k, form.elements[k].value])) } : {}) });
  }
  _coilsSubmit(form) {
    const whole = n => /^\s*\d{1,6}\s*$/.test(form.elements[n].value) ? +form.elements[n].value : 0;  // 0 is refused with the right message
    this._twoSteps("coils", this.t.coilsBusy, { turns_ratio: whole("turns_ratio"), max_current: whole("max_current") });
  }
  async _wifiSubmit(form) {
    const e = this._edit, v = n => form.elements[n].value, name = e.ssid || v("ssid"); e.name = name;
    this._twoSteps("wifi/connect", this.t.wifiBusy(name), { ssid: name, password: v("password"), ipv4_mode: e.mode, ...(e.mode === "static" ? { ipv4_setting: Object.fromEntries(IP_FIELDS.map(k => [k, v(k)])) } : {}) });
  }
  async _pairing() {
    const e = this._edit, r = await this._ask("eebus/status", this.t.eebusLoad); if (!r) return;
    e.info = r; this._render(); if (!r.paired) this._search();
  }
  async _search() {
    const e = this._edit; e.pick = ""; const r = await this._ask("eebus/devices", this.t.searching); if (!r) return;
    e.found = r.devices; if (e.found.length === 1) e.pick = e.found[0].ski; this._render();
  }
  // ---------- control and plan ----------
  // what OpenWallbox's own connection reports, and the plan; anyone in the household may see and use both
  async _loadCtrl(b, again) {
    const had = this._ctrl[b.id], key = `ctrl${b.id}`; if (!b.entry || this._asked.has(key) || (had && !again && Date.now() - had.at < 60000)) return;
    const ask = x => this._hass.callWS({ type: `${DOMAIN}/${x}`, entry_id: b.entry }); this._asked.add(key);
    let got; try { const [manager, plan] = await Promise.all([ask("manager"), ask("plan")]); got = { manager, plan }; } catch (_) { got = {}; }
    this._asked.delete(key); if (this._ctrl[b.id] !== had) return;  // something was changed meanwhile
    this._ctrl[b.id] = { ...got, at: Date.now() }; this._render();
  }
  async _send(command, data = {}) {
    const b = this._box; if (this._acting || !b) return null; this._acting = true; this._render();
    let r = null; try { r = await this._hass.callWS({ type: `${DOMAIN}/${command}`, entry_id: b.entry, ...data }); } catch (err) { this._toast(this._why(err)); }
    this._acting = false; if (r && r.error) { this._toast(this.t.ownErr[r.error] || this.t.failed); r = null; }
    this._ctrl[b.id] = { ...this._ctrl[b.id] }; this._loadCtrl(b, true); this._render(); return r;
  }
  _act(what) {
    const c = (this._ctrl[(this._box || {}).id] || {}).manager || {};
    if (what === "hold") this._send("manager/limit", { amps: 0 });
    else if (what === "go") this._send("manager/limit", { amps: c.amps ?? null });
    else if (what === "planstop") this._send("plan/stop");
    else if (what === "bill") this._billOpen();
    else if (what === "billclose") { this._bill = null; this._render(); }
    else if (what === "flat" || what === "own") { this._bill.rate = what; this._bill.errors = {}; this._render(); }
  }
  _decimal(text, lo, hi) { const x = text.trim(), v = /^\d{1,3}([.,]\d{1,5})?$/.test(x) ? +x.replace(",", ".") : NaN; return v >= lo && v <= hi ? v : null; }
  async _planSubmit(form) {
    const f = form.elements, kwh = this._decimal(f.kwh.value, 1, 200), kw = this._decimal(f.kw.value, 1, 22), until = f.until.value.slice(0, 5);
    this._planBad = { ...(kwh === null ? { kwh: 1 } : {}), ...(kw === null ? { kw: 1 } : {}), ...(/^\d\d:\d\d$/.test(until) ? {} : { until: 1 }) };
    if (Object.keys(this._planBad).length) { this._render(); const at = this.shadowRoot.querySelector('.plan [aria-invalid="true"]'); if (at) at.focus(); return; }
    this._send("plan/save", { kwh, kw, until });
  }
  async _do(what) {
    const e = this._edit, t = this.t; if (!e || e.busy) return;
    if (what === "close") { this._edit = null; this._render(); }
    else if (what === "back") { e.sure = false; this._render(); }
    else if (what === "ask") { e.sure = true; this._render(); }
    else if (what === "show") { e.show = !e.show; this._render(); }
    else if (what === "save") this._saveValues();
    else if (what === "enable") this._enable();
    else if (what === "unlink") { e.sure = false; this._saveValues({}); }
    else if (what === "free") { e.free = true; this._render(); }
    else if (what === "scan") this._scan();
    else if (what === "again") { this._edit = { kind: e.kind, id: e.id, entry: e.entry }; if (e.kind === "wifi") this._scan(); else { this._edit = null; this._open(e.kind, e.id); } }
    else if (what === "notify") { if (await this._ask("notify/save", t.saving, { done: e.info.done, offline: e.info.offline, dip: e.info.dip, hems: e.info.hems, to: e.info.to })) { this._edit = null; delete this._notes[e.id]; this._toast(t.saved); this._render(); } }
    else if (what === "restart") {
      const r = await this._ask("restart/save", t.saving, { on: e.info.on, own_meter: e.info.own }); if (!r || this._edit !== e) return;
      if (r.error) { e.fail = t.restartNeeds; this._render(); return; }
      this._edit = null; this._toast(t.saved); this._render(); this._loadDiary({ id: e.id, entry: e.entry }, true);
    }
    else if (what === "hotspotauto") {
      if (!await this._ask("hotspot/auto", t.saving, { on: e.info.auto }) || this._edit !== e) return;
      this._edit = null; this._toast(t.saved); this._render(); this._loadDiary({ id: e.id, entry: e.entry }, true);
    }
    else if (what === "askown") { e.sure = "own"; this._render(); }
    else if (what === "ownstart" || what === "ownstop") {  // Home Assistant starts the page anew with the changed setting, even before the answer
      const on = what === "ownstart"; resume = { id: e.id, at: Date.now() + 240000 }; e.sure = false;
      const r = await this._ask(on ? "manager/start" : "manager/stop", on ? t.ownBusy : t.ownStopBusy); resume = r ? { id: e.id, at: Date.now() } : null;
      delete this._ctrl[e.id]; if (r && this._edit === e) { this._edit = null; this._tab = "home"; this._toast(t.saved); } this._render();
    }
    else if (what === "test") { const r = await this._ask("notify/test", t.saving, { to: e.info.to }); if (r) { e.said = r.sent ? t.notifySent : t.notifyFailed; this._render(); } }
    else if (what === "form") { e.form = true; e.out = null; this._render(); }
    else if (what === "on" || what === "off" || what === "closeap") {
      const ap = what === "closeap", k = e.kind, r = await this._ask(ap ? "hotspot/close" : k, t[`${k}Busy`], ap ? {} : { enabled: what === "on" });
      if (this._edit !== e || !r) return;
      e.note = r.outcome !== "done" ? t[`${k}Pending`] : ap ? t.hotspotDone : t[`${k}Done`](what === "on"); this._render();
    }
    else if (what === "search") { e.note = ""; if (e.info) this._search(); else this._pairing(); }
    else if (what === "pair" || what === "unpair") {
      const r = await this._ask(`eebus/${what}`, what === "pair" ? t.pairing : t.unpairing, what === "pair" ? { ski: e.pick } : {});
      if (this._edit !== e) return;
      e.sure = false; if (r) { e.note = what === "pair" ? t.pairedNow : t.unpaired; e.info = null; e.found = null; await this._pairing(); } else this._render();
    }
  }

  // where the mouse is over a card: its light follows
  _light(e) {
    const c = e.pointerType === "mouse" && !calm.matches && e.target.closest && e.target.closest(".card"); if (!c) return;
    const r = c.getBoundingClientRect(), at = (v, a, size) => ((v - a) / size * 2 - 1).toFixed(2);
    this.style.setProperty("--lx", at(e.clientX, r.left, r.width)); this.style.setProperty("--ly", at(e.clientY, r.top, r.height));
  }
  // runs a change and lets the bright key glide from the old choice to the new one
  _glide(button, change) {
    const well = button.closest(".tabs, .seg"), on = '[aria-selected="true"], [aria-pressed="true"]', from = well && well.querySelector(on), a = from && from.getBoundingClientRect();
    change();
    const to = well && well.isConnected && well.querySelector(on); if (!a || !to || to === from || calm.matches) return;
    const b = to.getBoundingClientRect(); if (Math.abs(a.top - b.top) > 4) return;  // wrapped onto another line
    to.animate([{ transform: `translateX(${a.left - b.left}px)`, width: `${a.width}px` }, { transform: "none", width: `${b.width}px` }], { duration: 280, easing: "cubic-bezier(.3,.9,.3,1)", pseudoElement: "::before" });
  }

  // ---------- drawing ----------
  _render() {
    if (!this._hass || !this._config) return;
    const boxes = this._boxes(), t = this.t, dark = !!(this._hass.themes && this._hass.themes.darkMode);
    this.toggleAttribute("dark", dark);
    if (this.getAttribute("color") !== this._look.color) this.setAttribute("color", this._look.color);
    let box = boxes.find(b => b.id === this._sel) || boxes.find(b => b.charging) || boxes[0]; if (box) this._sel = box.id;  // stays, also when another one starts charging
    if (box && this._tab !== "history") { const open = (this._logs[box.id] || {}).open; this._loadLog(box, false, (box.charging && !open) || (open && !box.plugged) ? 30000 : 300000); if (this._tab === "settings") { this._loadNotes(box); this._loadDiary(box); } }
    if (box && this._tab !== "history") this._loadCtrl(box);
    const measured = boxes.filter(b => b.entry || b.meters);  // the phases, the charging log, and the diary
    if (this._tab === "history" && !measured.length) this._tab = "home";
    if (this._tab === "history" && !measured.includes(box)) box = measured[0];
    this._box = box;
    const view = !box && this._tab !== "settings" ? this._empty() : this._tab === "home" ? this._home(boxes, box) : this._tab === "history" ? this._history(measured, box) : this._settings(boxes, box);
    const next = document.createElement("div");
    next.innerHTML = `<header class="head"><div class="ttl"><button class="menu" data-menu aria-label="${t.menu}" ${this._narrow ? "" : "hidden"}>${I.menu}</button><div><h1>${t[this._tab]}</h1>${this._tab === "home" && box ? this._status(boxes) : ""}</div></div>
      <div class="tabs" role="tablist">${["home", ...(measured.length ? ["history"] : []), "settings"].map(k => `<button role="tab" data-tab="${k}" aria-selected="${k === this._tab}">${I[k]}${t[k]}</button>`).join("")}</div></header>
      ${this._outdated ? `<div class="card fresh" role="status" data-key="fresh"><p>${t.updated}</p><button class="btn go" data-reload>${t.reload}</button></div>` : ""}
      <main class="view" data-key="${this._tab}">${view}</main>`;
    morph(this._page, next);
    if (this._saved) { this._saved = false; this._toast(t.saved); }
    const net = this.shadowRoot.querySelector("select[data-net]"); if (net && net.value !== this._edit.ssid) net.value = this._edit.ssid;
    const to = this.shadowRoot.querySelector("select[data-to]"); if (to && this._edit.info) to.value = this._edit.info.to;
    const at = this.shadowRoot.querySelector("select[data-amps]"); if (at && this.shadowRoot.activeElement !== at) at.value = at.dataset.value;
    const car = this.shadowRoot.querySelector("select[data-car]"); if (car && this._bill) car.value = this._bill.vehicle;
    const month = this.shadowRoot.querySelector("select[data-month]"); if (month && month.value !== this._month) month.value = this._month;
    this.shadowRoot.querySelectorAll("select[data-link]").forEach(s => { const v = this._edit.sel[s.dataset.link]; if (s.value !== v) s.value = v; });
    this.shadowRoot.querySelectorAll("select[data-entity]").forEach(s => { if (s.value !== s.dataset.value && this.shadowRoot.activeElement !== s) s.value = s.dataset.value; });
  }
  _empty() {
    const t = this.t;
    return `<section class="card empty"><h2>${t.none}</h2><p>${t.noneText}</p><a class="chip" href="${CONFIG_URL}">${I.plus}${t.add}</a></section>`;
  }
  _tiles(boxes, box) {
    if (boxes.length < 2) return "";
    const t = this.t;
    return `<section class="tiles" aria-label="${t.home}">${boxes.map(b => {
      const say = !b.online ? t.offline : b.charging ? `${t.charging}${b.soc !== null ? `, ${this.num(b.soc, 0)} %` : ""}` : b.power !== null ? t.idle : t[b.say || "ready"];
      const val = !b.online ? "" : b.power !== null ? `<span class="big num"><span data-roll>${this.num(b.power / 1000, 1)}</span><small>kW</small></span>` : b.max !== null ? `<span class="cap num">${t.max} ${this.num(b.max, 0)} A</span>` : "";
      return `<button class="card tile ${b.online && b.charging ? "lit" : ""}" data-key="${b.id}" data-box="${b.id}" aria-pressed="${b === box}"><span class="nm">${esc(b.name)}</span><span class="st"><i class="lamp ${!b.online ? "bad" : b.charging ? "on" : ""}"></i>${say}</span>${val}</button>`;
    }).join("")}</section>`;
  }
  _status(boxes) {
    const t = this.t, down = boxes.filter(b => !b.online), load = boxes.filter(b => b.charging);
    const look = boxes.filter(b => (b.online && b.alerts.length) || b.twin || this._hems(b) === "disconnected");
    const kw = load.length > 1 ? `, ${this.num(load.reduce((s, b) => s + b.power, 0) / 1000, 1)} kW` : "";  // one alone is shown below anyway
    return down.length ? `<p class="sub bad"><i class="lamp"></i><span>${esc(down.map(b => b.name).join(", "))} ${t.offline}</span></p>`
      : look.length ? `<p class="sub bad"><i class="lamp"></i><span>${esc(t.check(look.map(b => b.name).join(", ")))}</span></p>`
      : `<p class="sub num"><i class="lamp"></i><span>${t.ok}, ${t.reach(boxes.length, boxes.length)}${kw}</span></p>`;
  }
  _home(boxes, box) {
    const t = this.t, conn = this._conn ? this._connections(box) : "", wide = this.clientWidth > 900;  // the details get a card of their own where the two others stand side by side
    return `${this._tiles(boxes, box)}
      <div class="top ${box.meters || box.vals ? "" : "slim"}" data-key="${box.id}"><section class="card main"><div class="c-head"><h2>${esc(box.name)}</h2><span class="state"><i class="lamp ${!box.online ? "bad" : box.charging ? "on" : ""}"></i>${!box.online ? t.offline : box.charging ? t.charging : box.power !== null ? t.idle : t[box.say || "ready"]}</span></div>
        ${box.online ? "" : `<div class="warn">${I.alert}<span>${t.offlineLong}${this._hass.user && this._hass.user.is_admin ? ` <a class="link" href="${CONFIG_URL}">${t.newAddress}</a>` : ""}${this._mayDiagnose() && box.entry ? ` <button class="link" data-diag="${esc(box.entry)}">${t.diagOffline}</button>` : ""}</span></div>`}
        ${box.online ? box.alerts.map(k => `<div class="warn">${I.alert}<span>${t.alerts[k]}${this._admin() && box.entry ? ` <button class="link" data-set="load" data-go data-box-id="${esc(box.id)}">${t.view}</button>` : ""}</span></div>`).join("") : ""}
        ${this._unit(box, box.meters || box.vals ? "" : this._reads(box))}
        ${box.meters || box.vals ? this._reads(box) : ""}
        ${wide ? "" : conn}</section>
        ${this._charge(box)}</div>${conn && wide ? `<section class="card" data-key="conn">${conn}</section>` : ""}${this._plan(box)}${this._log(box, true)}`;
  }
  // the maximum current stands with the charging values as long as these leave room for it, else with the connections
  _room(b) { const L = b.links; return !b.own && (!b.linked || !(L.vehicle || L.vehicle_connected || L.charge_mode)); }
  _reads(box) {
    const t = this.t, amp = (k, n) => { const v = box.val(k); return v === null ? "" : `<span class="nb">${this.num(v, 0)} A ${t.phasesOf(n)}</span>`; }, max = [amp("max_current_3p", 3), amp("max_current_1p", 1)].filter(Boolean).join(" "), id = box.ids.max_current_3p || box.ids.max_current_1p;
    return `<div class="reads">${[this._onLan(box) ? "lan:lan" : "wifi:wlan", "eebus:eebus", ...(!this._room(box) && max ? [] : ["firmware:firmware"]), "cellular:cellular"].map(p => { const [k, key] = p.split(":"); const id = box.ids[key], opens = k !== "firmware";
          return id ? `<button class="read" ${opens ? `data-conn aria-expanded="${!!this._conn}"` : `data-more="${id}"`}><span>${I[k]}${t[k]}${opens ? I.more.replace("<svg", '<svg class="more"') : ""}</span>${k === "eebus" && this._hems(box) === "disconnected" ? `<b class="bad">${esc(this._text(box.st("eebus_connection")))}</b>` : `<b>${esc(this._text(box.st(key)))}</b>`}</button>` : ""; }).join("")}${!this._room(box) && max ? `<button class="read" data-more="${id}" title="${t.dip}"><span>${I.max}${t.maxCurrent}</span><b class="num">${max}</b></button>` : ""}</div>`;
  }
  // whether the paired energy manager is connected right now: "connected", "disconnected" or null if nobody knows
  _hems(b) { const s = b.online && b.st("eebus_connection"); return s && !DEAD.has(s.state) ? s.state : null; }
  // the wallbox is in the network by cable: LAN is on and there is no Wi-Fi connection
  _onLan(b) { const s = k => (b.st(k) || {}).state; return s("lan") === "enabled" && ["disabled", "disconnected"].includes(s("wlan")); }
  // what the wallbox reports about its connections; it has no local value for the Wi-Fi signal
  _connections(b) {
    // the state of these two is the name of the network or device, unless it is one of the fixed words
    const t = this.t, named = { wlan: [t.connected, t.network, "disabled", "disconnected"], eebus: [{ connected: t.eebusUp, disconnected: t.eebusDown }[this._hems(b)] || t.paired, t.name, "paired", "not_paired"] };
    const part = (icon, key, ...names) => { const s = b.st(key); if (!s) return "";
      const [yes, label, ...words] = named[key] || [], rows = yes && !DEAD.has(s.state) && !words.includes(s.state) ? [[t.state, yes], [label, s.state]] : [[t.state, this._text(s)]];
      for (const n of names) { const v = s.attributes[n]; if (v !== undefined && v !== null && v !== "") rows.push([t[n], n === "rssi" ? `${v} dBm` : n === "ipv4_mode" ? (v === "static" ? t.ipFixed : t.ipAuto) : v]); }
      return `<section data-key="${key}"><h3>${I[icon]}${t[icon]}</h3><dl>${rows.map(([l, v]) => `<dt>${l}</dt><dd>${esc(String(v))}</dd>`).join("")}</dl>${(["wifi", "eebus", "cellular"].includes(icon) || (icon === "lan" && s.state === "enabled")) && this._admin() && b.online && b.entry ? `<button class="link" data-set="${icon}" data-go>${t[`${icon}Change`]}</button>` : ""}</section>`; };
    return `<div class="conn" role="group" data-box-id="${esc(b.id)}" aria-label="${t.conn}">${part("wifi", "wlan", "ipv4_mode", "ip_address", "subnet_mask", "gateway", "dns_server", "hostname", "mac_address")}${part("lan", "lan", "ipv4_mode", "ip_address", "subnet_mask", "gateway", "dns_server", "hostname", "mac_address")}${part("cellular", "cellular", "rssi", "apn")}${part("eebus", "eebus", "brand", "model")}
      ${b.url ? `<footer><dl><dt>${t.address}</dt><dd>${esc(b.url.replace(/^https?:\/\//, "").replace(/\/$/, ""))}</dd></dl><a class="link" href="${esc(b.url)}" target="_blank" rel="noopener noreferrer">${t.netOpen}</a></footer>` : ""}</div>`;
  }
  // the device as a front view (housing, glass front with status light, Type 2 connector) and beside it one meter per phase, or what else there is to say
  _unit(b, beside) {
    const t = this.t, led = !b.online ? "bad" : b.charging ? "go" : "ok", ids = b.meters || ["", "", ""], vals = b.vals || ids.map(id => { const v = id && this._hass.states[id] ? parseFloat(this._hass.states[id].state) : NaN; return Number.isFinite(v) ? v : null; });
    const need = Math.max(b.max ?? 16, ...vals.map(v => Math.abs(v ?? 0))), end = [16, 20, 25, 32, 40, 50, 63, 80, 100, 125, 160, 200].find(x => x >= need) || Math.ceil(need);
    const pins = [[-9, -13, 3], [9, -13, 3], [-17, 2, 4.6], [0, 2, 4.6], [17, 2, 4.6], [-9, 17, 4.6], [9, 17, 4.6]];
    const say = !b.online ? t.offline : b.charging ? t.charging : t.ready;
    return `<div class="unit"><svg class="dev" viewBox="0 0 200 270" role="img" aria-label="${esc(b.name)}, ${say}">
      <defs><linearGradient id="g-body" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#fdfdfe"/><stop offset="1" stop-color="#cfd6dd"/></linearGradient>
        <linearGradient id="g-glass" x1="0" y1="0" x2=".7" y2="1"><stop offset="0" stop-color="#2d363f"/><stop offset=".5" stop-color="#171d23"/><stop offset="1" stop-color="#0e1216"/></linearGradient>
        <linearGradient id="g-cable" x1="0" y1="0" x2="0" y2="1"><stop offset="0" class="cab" stop-color="#1a2026"/><stop offset=".55" class="cab" stop-color="#1a2026"/><stop offset="1" class="cab" stop-color="#1a2026" stop-opacity="0"/></linearGradient>
        <filter id="g-shadow" x="-30%" y="-20%" width="170%" height="160%"><feDropShadow dx="7" dy="10" stdDeviation="9" flood-color="#0a1118" flood-opacity=".32"/></filter></defs>
      <rect x="95" y="212" width="10" height="56" fill="url(#g-cable)"/><rect x="89" y="208" width="22" height="13" rx="3" class="plug" fill="#2a323a"/>
      <rect x="26" y="8" width="148" height="204" rx="22" fill="url(#g-body)" filter="url(#g-shadow)"/><rect x="26.75" y="8.75" width="146.500" height="202.500" rx="21.250" fill="none" stroke="#fff" stroke-opacity=".7" stroke-width="1.500"/>
      <rect x="37" y="19" width="126" height="182" rx="13" fill="url(#g-glass)"/><path d="M50 19h62L37 128V32a13 13 0 0 1 13-13z" fill="#fff" opacity=".045"/>
      <rect class="led ${led}" x="68" y="42" width="64" height="3.500" rx="1.750"/>
      <circle cx="100" cy="126" r="42" fill="#0a0d10" stroke="#3a444e" stroke-width="1.500"/><path d="M74 104a34 34 0 1 0 52 0z" fill="#1b2127" stroke="#4a5560" stroke-width="1.200"/>
      ${pins.map(([x, y, q]) => `<circle cx="${100 + x}" cy="${127 + y}" r="${q}" fill="#07090b" stroke="#6b7782" stroke-width="1.200"/>`).join("")}</svg>
      ${beside || `<div class="meters"><span class="label">${b.byLink || b.vals ? t.currents : t.current}</span>${ids.map((id, i) => `<button class="meter" data-more="${esc(id)}" ${id ? "" : "disabled"}><span>L${i + 1}</span>
        <span class="track ${b.online && b.charging && Math.abs(vals[i] ?? 0) >= FLOW_A ? `flow p${i + 1}` : ""}"><i style="--v:${clamp(Math.abs(vals[i] ?? 0) / end, 0, 1).toFixed(3)}"></i></span><b class="num" data-roll>${this._amp(vals[i])}</b></button>`).join("")}
        <div class="scale num" aria-hidden="true"><span>0</span><span>${this.num(end / 2, end % 2 ? 1 : 0)}</span><span>${end} A</span></div></div>`}</div>`;
  }
  _charge(b) {
    const t = this.t, L = b.links, ctl = (this._ctrl[b.id] || {}).manager || {}, i3 = b.val("max_current_3p"), i1 = b.val("max_current_1p");
    const limit = (label, i, n) => i === null ? "" : `<div><span>${label}</span><span class="num"><b>${this.num(i, 0)} A</b> ≈ ${this.num(i * 230 * n / 1000, 1)} kW</span></div>`;
    // With a car plugged in but no state of charge, what it has got so far takes that place.
    const blind = b.soc === null && b.plugged, lead = blind && b.energy && !b.total, open = b.charging && (this._logs[b.id] || {}).open;
    const facts = [
      (L.charge_power || b.vals) && [L.charge_power || "", b.power === null ? "–" : `${this.num(b.power / 1000, 1)} kW`, t.power],
      L.charge_current ? [L.charge_current, this._amp(b.amps), t.valueNames.charge_current + (b.active ? `, <span class="nb">${t.phasesOf(b.active)}</span>` : "")] : b.active && [L.active_phases, t.phasesOf(b.active), t.valueNames.active_phases],
      b.say && ["", ctl.stopped ? "0 A" : ctl.limit ? this._amp(ctl.limit) : "–", t.ownLimit],
      b.vals && open && ["", `≈ ${this.num(open.kwh, 1)} kWh`, t.session],
      L.session_energy && !lead && [L.session_energy, b.energy ? this._energy(b.energy) : "–", b.total ? t.total : t.session],
      L.total_energy && !b.total && [L.total_energy, b.sum ? this._energy(b.sum) : "–", t.total],
    ].filter(Boolean);
    const lit = b.soc === null ? 0 : clamp(Math.round(b.soc / 5), 0, 20);  // 20 cells of 5 %; the next one pulses while charging
    const zone = (this._hass.config || {}).time_zone, clock = x => new Date(x * 1000).toLocaleTimeString(this._hass.language, { hour: "2-digit", minute: "2-digit", ...(zone ? { timeZone: zone } : {}) });
    const soc = lead ? `<button class="soc" data-key="lead" data-more="${esc(L.session_energy)}"><span>${t.session}<b class="huge num" data-roll>${this._energy(b.energy)}</b></span><small class="num">${[open && t.since(esc(clock(open.start))), t.socUnknown].filter(Boolean).join(", ")}</small></button>`
      : L.vehicle_soc && !blind && !b.away ? `<button class="soc" data-key="soc" data-more="${L.vehicle_soc}"><span>${t.soc}<b class="huge num" data-roll>${b.soc === null ? "–" : `${this.num(b.soc, 0)} %`}</b></span>
      <span class="cells ${b.soc !== null && b.soc < 15 ? "low" : ""}" aria-hidden="true">${[...Array(20)].map((_, n) => `<i class="${n < lit ? "full" : n === lit && b.charging ? "next" : ""}"></i>`).join("")}</span></button>` : "";
    const set = this._admin() && b.entry ? (text => `<button class="link" data-set="values" data-go>${text}</button>`) : () => "";
    const twin = b.twin ? `<div class="note wrong"><p>${esc(t.twin(b.twin.name))}</p>${set(t.change)}</div>` : "";
    const wrong = b.misfit.length ? `<div class="note wrong"><p>${esc(b.misfit.map(k => this._misfit(k, L[k])).join(" "))}</p>${set(t.change)}</div>` : "";
    return `<section class="card side ${b.online && b.charging ? "lit" : ""}" data-box-id="${esc(b.id)}"><div class="c-head"><h2>${b.linked || b.own ? t.charge : t.maxCurrent}</h2></div>
      ${soc}${facts.length ? `<div class="facts">${facts.map(([id, v, l]) => `<button class="fact" data-more="${id}" ${id ? "" : "disabled"}><b class="huge num" data-roll>${esc(v)}</b><span>${l}</span></button>`).join("")}</div>` : ""}<div class="car">${this._vehicle(b)}${this._control(b)}</div>${twin}${wrong}
      ${!this._room(b) ? "" : `<div class="limits ${b.linked ? "low" : ""}">${b.linked ? `<span class="label">${t.maxCurrent}</span>` : ""}${limit(t.phase3, i3, 3)}${limit(t.phase1, i1, 1)}${i3 === null && i1 === null ? "<div>–</div>" : ""}<p class="hint">${t.dip}</p></div>`}
      ${b.linked || b.own ? "" : `<div class="note"><span class="label">${t.link}</span><p>${t.linkText}</p>${set(t.valuesDo)}</div>`}</section>`;
  }

  // the car and EVCC's charging mode, which can be switched here
  _vehicle(b) {
    const t = this.t, L = b.links, states = this._hass.states, id = L.vehicle || L.vehicle_connected, on = L.vehicle_connected && states[L.vehicle_connected];
    const plug = on && !DEAD.has(on.state) ? (on.state === "on" ? t.plugged : t.unplugged) : "";
    const car = id && !b.misfit.includes("vehicle") ? `<button class="line" data-more="${esc(id)}"><span>${t.valueNames.vehicle}</span><span><b>${esc(b.guest ? t.guest : L.vehicle ? this._car(states[L.vehicle]) : plug || "–")}</b>${L.vehicle && plug ? `<small>${plug}</small>` : ""}</span></button>` : "";
    const m = L.charge_mode && states[L.charge_mode], opts = m && m.attributes.options || []; if (!opts.length) return car;
    const evcc = ((this._hass.entities || {})[L.charge_mode] || {}).platform === EVCC, name = o => evcc && t.modes[o] || (this._hass.formatEntityState ? this._hass.formatEntityState(m, o) : o);
    const now = this._want && this._want.id === L.charge_mode ? this._want.option : m.state, dead = m.state === "unavailable" ? "disabled" : "", label = t.valueNames.charge_mode;
    return car + (opts.length > 4 ? `<div class="row"><span>${label}</span><select data-entity="${esc(L.charge_mode)}" data-value="${esc(m.state)}" aria-label="${label}" ${dead}>${(opts.includes(m.state) ? opts : [m.state, ...opts]).map(o => `<option value="${esc(o)}" ${o === m.state ? "selected" : ""}>${esc(name(o))}</option>`).join("")}</select></div>`
      : `<div class="modes" data-key="modes"><span class="label">${label}</span><div class="seg" role="group" aria-label="${label}">${opts.map(o => `<button data-option="${esc(o)}" data-on="${esc(L.charge_mode)}" aria-pressed="${o === now}" ${dead}>${esc(name(o))}</button>`).join("")}</div></div>`);
  }

  // stopping, resuming and the current, over OpenWallbox's own connection; a running plan does that itself
  _control(b) {
    const t = this.t, c = this._ctrl[b.id] || {}, m = c.manager; if (!b.own || !m || !m.on) return "";
    if (!m.connected) return `<div class="modes" data-key="own"><p class="warn">${I.alert}<span>${t.ownDown}</span></p></div>`;
    const dis = this._acting ? "disabled" : "", max = Math.floor(m.max || b.max || 16), all = []; for (let a = 6; a <= max; a++) all.push(a); if (m.amps && !all.includes(m.amps)) all.push(m.amps);
    const plug = b.links.vehicle_connected || typeof m.plugged !== "boolean" ? "" : `<div class="line" data-key="plug"><span>${t.valueNames.vehicle}</span><span><b>${m.plugged ? t.plugged : t.unplugged}</b></span></div>`, echo = b.blind ? `<div class="note" data-key="blind"><p>${t.ownMeter}</p>${this._admin() ? `<button class="link" data-set="values" data-go>${t.ownMeterDo}</button>` : ""}</div>` : "";
    if (c.plan && c.plan.plan) return plug + echo;
    return `${plug}<div class="modes" data-key="own"><span class="label">${t.ownCtl}</span><div class="seg" role="group" aria-label="${t.ownCtl}"><button data-act="go" aria-pressed="${!m.stopped}" ${dis}>${t.ownGo}</button><button data-act="hold" aria-pressed="${m.stopped}" ${dis}>${t.ownHold}</button></div></div>
      <div class="row bare2" data-key="amps"><span>${t.ownAmps}</span><select data-amps data-value="${m.amps ?? ""}" aria-label="${t.ownAmps}" ${dis || (m.stopped ? "disabled" : "")}><option value="">${t.ownFree}</option>${all.map(a => `<option value="${a}">${this.num(a, a % 1 ? 1 : 0)} A</option>`).join("")}</select></div>${echo}`;
  }
  // The charging plan: a short form, and while one runs, what it does and when.
  _plan(b) {
    const t = this.t, c = (this._ctrl[b.id] || {}).plan, lang = this._hass.language, tz = (this._hass.config || {}).time_zone, zone = tz ? { timeZone: tz } : {}; if (!c || (!c.plan && !(c.way && (c.measured || c.timed)))) return "";
    const p = c.plan, dis = this._acting ? "disabled" : "", clock = x => new Date(x * 1000).toLocaleTimeString(lang, { hour: "2-digit", minute: "2-digit", ...zone }), frame = (state, x) => `<section class="card plan" data-key="plan"><div class="c-head"><h2>${t.plan}</h2>${state}</div>${x}</section>`;
    if (!p) {
      const bad = this._planBad || {}, point = this.num(1.5, 1).charAt(1), field = (k, label, attrs, value) => `<label class="f" data-key="${k}"><span>${label}</span><input name="${k}" ${attrs} autocomplete="off" value="${esc(value)}" aria-invalid="${!!bad[k]}"><small class="bad">${bad[k] ? t.planErr[k] : ""}</small></label>`;
      return frame("", `<p>${t.planHint[c.tariff ? "tariff" : "none"]}${c.timed ? ` ${t.planTimed}` : ""}</p><form data-form="_planSubmit" novalidate>${field("kwh", t.planKwh, 'type="text" inputmode="decimal"', "20")}${field("until", t.planUntil, 'type="time"', "07:00")}${field("kw", t.planKw, 'type="text" inputmode="decimal"', String(c.kw).replace(".", point))}<button class="btn go" ${dis}>${t.planDo}</button></form>`);
    }
    const state = p.ready ? "ready" : p.stuck ? "stuck" : p.on === false ? "cheap" : p.on === null ? "start" : b.charging ? "charging" : c.timed && b.plugged ? "may" : "car", part = clamp(p.done / p.kwh, 0, 1), day = new Date(p.until * 1000).toLocaleDateString(lang, { weekday: "short", ...zone });
    const runs = []; for (const h of p.hours.filter(x => x.use)) { const last = runs[runs.length - 1]; const end = h.end ?? h.at + 3600; if (last && last[1] === h.at) last[1] = end; else runs.push([h.at, end]); } const end = x => Math.min(x, p.until);
    const given = p.hours.map(h => h.price).filter(v => v !== null), lo = Math.min(0, ...given), hi = Math.max(...given), mean = given.reduce((x, v) => x + v, 0) / (given.length || 1), every = p.hours.length > 16 ? 6 : p.hours.length > 8 ? 3 : 2;
    const fine = v => new Intl.NumberFormat(lang, { style: "currency", currency: this._hass.config && this._hass.config.currency || "EUR", maximumFractionDigits: 4 }).format(v), hour = x => +new Intl.DateTimeFormat("en-GB", { hour: "2-digit", hourCycle: "h23", ...zone }).format(x * 1000);
    const times = runs.map(([x, y]) => `${clock(x)}–${clock(end(y))}`).join(", ");
    return frame(`<span class="state"><i class="lamp ${state === "stuck" ? "bad" : state === "charging" ? "on" : ""}"></i>${t.planState[state]}</span>`, `<div class="sums"><div><b class="num">${c.timed ? "≈ " : ""}${t.planOf(this.num(p.done, 1), this.num(p.kwh, p.kwh % 1 ? 1 : 0))}</b><span>${c.timed ? t.planGuess : t.planDone}</span></div><div><b class="num">${esc(`${day} ${clock(p.until)}`)}</b><span>${t.planUntil}</span></div>${p.cost !== null ? `<div><b class="num">${esc(this._money(this._hass.config && this._hass.config.currency).say(p.cost))}</b><span>${t.planCost}</span></div>` : ""}</div>
      <span class="track ${state === "charging" ? "flow p1" : ""}" role="progressbar" aria-label="${t.planDone}" aria-valuemin="0" aria-valuemax="100" aria-valuenow="${Math.round(part * 100)}"><i style="--v:${part.toFixed(3)}"></i></span>
      ${state === "stuck" ? `<p class="bad" role="status">${t.planStuck}</p>` : ""}${p.short !== null ? `<p class="bad" role="status">${esc(t.planShort(clock(p.until), this.num(p.short, 0)))}</p>` : ""}${p.ready ? `<p>${t.planReady}</p>` : ""}
      ${p.hours.length ? `<div data-key="hours"><div class="hours" aria-hidden="true">${p.hours.map(h => `<i class="${h.use ? "use" : ""} ${h.price === null ? "guess" : ""}" style="--h:${Math.round(8 + 92 * clamp(((h.price ?? mean) - lo) / (hi - lo || 1), 0, 1))}%" title="${esc(`${clock(h.at)}${h.price === null ? "" : `: ${fine(h.price)}`}`)}"></i>`).join("")}</div></div><div class="ticks num" aria-hidden="true">${p.hours.map((h, i) => `<span>${hour(h.at) % every || i > p.hours.length - 2 ? "" : clock(h.at)}</span>`).join("")}</div>` : ""}
      <div class="foot">${p.hours.length ? `<p class="num">${esc(t.planTimes(times))}</p>` : ""}<button class="btn" data-act="planstop" ${dis}>${t.planStop}</button></div>`);
  }

  // ---------- history ----------
  _key() { return this._box ? `${this._box.id}|${this._range}` : ""; }
  async _load(again) {
    if (this._tab !== "history" || !this._box) return;
    this._loadLog(this._box, again); this._loadDiary(this._box, again); if (!this._box.meters) return;
    const key = this._key(); if (!again && this._hist && this._hist.key === key && Date.now() - this._hist.end < 60000) return;
    const ids = (this._box.meters || []).filter(Boolean), end = Date.now(), start = end - RANGES[this._range] * 3600000;
    if (!this._hist || this._hist.key !== key) { this._hist = { key, loading: true, end }; this._render(); }
    let hist;
    try {
      const r = ids.length ? await this._hass.callWS({ type: "history/history_during_period", start_time: new Date(start).toISOString(), end_time: new Date(end).toISOString(), entity_ids: ids, minimal_response: true, no_attributes: true }) : {};
      hist = { key, start, end, rows: r || {} };
    } catch (_) { hist = { key, end, failed: true }; }
    if (this._key() !== key) return;  // another wallbox or period was chosen meanwhile
    this._hist = hist; this._render();
  }
  async _loadLog(b, again, age = 60000) {
    const had = this._logs[b.id]; if (!b.entry || !(b.links.charge_power || b.own) || this._asked.has(b.id) || (had && !again && Date.now() - had.at < age)) return;
    this._asked.add(b.id); let got; try { got = await this._hass.callWS({ type: `${DOMAIN}/log`, entry_id: b.entry }); } catch (_) { got = { failed: true }; }
    this._asked.delete(b.id); this._logs[b.id] = { ...got, at: Date.now() }; this._render();
  }
  async _loadDiary(b, again) {
    const had = this._diaries[b.id], key = `diary${b.id}`; if (!b.entry || this._asked.has(key) || (had && !again && Date.now() - had.at < 60000)) return;
    this._asked.add(key); let got; try { got = await this._hass.callWS({ type: `${DOMAIN}/diary`, entry_id: b.entry }); } catch (_) { got = { failed: true }; }
    this._asked.delete(key); this._diaries[b.id] = { ...got, at: Date.now() }; this._render();
  }
  // how many notifications are on, for the overview in the settings
  async _loadNotes(b) {
    if (!b.entry || !this._admin() || b.id in this._notes) return;
    this._notes[b.id] = null;
    try { const n = await this._hass.callWS({ type: `${DOMAIN}/notify`, entry_id: b.entry }); this._notes[b.id] = [n.done, n.offline, n.dip, n.hems].filter(Boolean).length; this._render(); } catch (_) { /* the row shows no number then */ }
  }
  async _drop(start) {  // asks once, inline, like the restart
    clearTimeout(this._sureTimer);
    const key = `log${start}`, b = this._box;
    if (this._sure !== key) { this._sure = key; this._sureTimer = setTimeout(() => { this._sure = null; this._render(); }, 4000); this._render(); return; }
    this._sure = null;
    try { await this._hass.callWS({ type: `${DOMAIN}/log/delete`, entry_id: b.entry, start }); } catch (err) { this._toast(this._why(err)); }
    this._loadLog(b, true);
  }
  _long(s) { const t = this.t, m = Math.max(1, Math.round(s / 60)); return m >= 2880 ? t.days(Math.round(m / 1440)) : t.minutes(Math.floor(m / 60), m % 60); }
  // Known weak points of this wallbox, from what it reports now and from the diary: [name, ok | mild | bad, text, setting that helps]
  // The number of the calendar day in the time zone of Home Assistant: last evening is yesterday, not today.
  _day(at) {
    const tz = this._hass.config && this._hass.config.time_zone;
    return Date.parse(new Date(at * 1000).toLocaleDateString("en-CA", { year: "numeric", month: "2-digit", day: "2-digit", ...(tz ? { timeZone: tz } : {}) })) / 86400000;
  }
  _checks(b) {
    const t = this.t, S = t.checkSay, st = k => { const s = b.st(k); return s && !DEAD.has(s.state) ? s : null; }, found = [];
    if (!b.online) return [["reach", "bad", S.offline]];
    const d = this._diaries[b.id], known = !!d && !d.failed, now = Date.now() / 1000, from = now - 30 * 86400, span = known ? t.checkSpan(this._day(now) - this._day(Math.max(from, d.since))) : "";
    const events = known ? d.events.filter(e => (e.end ?? e.at) > from) : [], boots = events.filter(e => e.kind === "reboot"), drops = events.filter(e => e.kind === "hems").length;
    const outs = events.filter(e => e.kind === "offline" && !boots.some(r => Math.abs(e.at - r.at) < 300)), down = outs.reduce((x, e) => x + e.end - Math.max(e.at, from), 0), many = outs.length > 2 || down > 3600;  // a restart is no outage
    if (known) found.push(["reach", many ? "mild" : "ok", outs.length ? S.outs(outs.length, this._long(down), span) + (many ? `.${S.outMany}` : "") : S.noOut(span)]);
    const lan = st("lan"), wifi = st("wlan"), cable = this._onLan(b) || !!(lan && lan.state === "enabled" && lan.attributes.ip_address), net = cable ? lan : wifi && !["disabled", "disconnected"].includes(wifi.state) ? wifi : null;
    if (net) {
      const breaks = outs.length + drops, shaky = !cable && breaks > 1, moved = events.some(e => e.kind === (cable ? "lan_ip" : "wifi_ip")), mode = net.attributes.ipv4_mode;
      found.push(["net", shaky ? "mild" : "ok", cable ? S.cable : shaky ? S.wifiBad : known && !breaks ? S.wifi : S.wifiPlain]);
      if (mode) found.push(["address", mode !== "static" && moved ? "mild" : "ok", mode === "static" ? S.fixed : moved ? S.moved : known ? S.router : S.routerPlain, cable ? "lan" : "wifi"]);
    }
    const hems = this._hems(b), pair = st("eebus");
    if (hems || (pair && pair.state !== "not_paired")) found.push(["eebus", hems === "disconnected" ? "bad" : drops > 2 ? "mild" : "ok", hems === "disconnected" ? S.down : drops > 2 ? S.drops(drops, span) : hems ? S.up : S.paired, "eebus"]);
    if (st("load_management")) found.push(["load", b.alerts.length ? "bad" : "ok", b.alerts.length ? b.alerts.map(k => t.alerts[k]).join(" ") : S.loadOk, "load"]);
    const ap = st("hotspot"); if (ap) found.push(["hotspot", ap.state === "enabled" ? "mild" : "ok", ap.state !== "enabled" ? S.apOff : known && d.close_hotspot ? S.apAuto : S.apOn, "hotspot"]);
    const rank = { bad: 0, mild: 1, ok: 2 }; return found.map((x, i) => [x, i]).sort(([x, i], [y, j]) => rank[x[1]] - rank[y[1]] || i - j).map(([x]) => x);
  }
  _checkup(b) {
    const t = this.t, list = this._checks(b), open = list.filter(x => x[1] !== "ok"), worst = open.length ? open[0][1] : "ok";
    return `<section class="card group checkup" data-key="check-${b.id}"><h2>${t.checkup}</h2><p class="sum ${worst}"><i class="lamp ${worst}"></i>${open.length ? t.checkHints(open.length) : t.checkOk}</p>
      <ul>${list.map(([k, level, say, go]) => `<li data-key="${k}" class="${level}"><i class="lamp ${level}" role="img" aria-label="${t.checkLevel[level]}"></i><span><b>${t.checkNames[k]}</b><small>${esc(say)}</small>${level !== "ok" && go && this._admin() && b.entry ? `<button class="link" data-set="${go}" data-go>${t.view}</button>` : ""}</span></li>`).join("")}</ul></section>`;
  }
  // What happened to the wallbox itself, the latest first, with the outages of the last 30 days.
  _diary(b) {
    const t = this.t, lang = this._hass.language, d = this._diaries[b.id], tz = this._hass.config && this._hass.config.time_zone, zone = tz ? { timeZone: tz } : {}, frame = x => `<section class="card log diary" data-key="diary"><div class="c-head"><h2>${t.diary}</h2></div>${x}</section>`;
    if (!b.entry) return "";
    if (!d || d.failed) return frame(`<p>${d ? t.diaryFail : t.loading}</p>`);
    const day = x => new Date(x * 1000).toLocaleDateString(lang, { weekday: "short", day: "numeric", month: "numeric", ...zone }), clock = x => new Date(x * 1000).toLocaleTimeString(lang, { hour: "2-digit", minute: "2-digit", ...zone });
    const long = s => this._long(s), now = Date.now() / 1000, from = now - 30 * 86400, end = e => e.open ? now : e.end, all = d.events.filter(e => t.diaryKinds[e.kind]).sort((x, y) => y.at - x.at), out = all.filter(e => e.kind === "offline" && end(e) > from), down = out.reduce((x, e) => x + end(e) - Math.max(e.at, from), 0);
    const say = e => { const k = e.auto ? e.kind === "hotspot" ? t.diaryClosed : t.diaryAuto : t.diaryKinds[e.kind]; return Array.isArray(k) ? k[["disabled", "not_paired"].includes(e.new) ? 1 : 0] : k; }, turn = (x, y) => `${x} → ${y}`, val = x => x === "disabled" ? t.diaryOff : x;
    const more = e => {
      if (e.end !== undefined) return e.open ? t.diaryNow : long(e.end - e.at);
      if (e.kind === "dip") { const o = e.old, n = e.new, parts = [["a", t.dipA], ["b", t.dipB]].filter(([g]) => o[g] !== n[g]).map(([g, name]) => `${name}: ${turn(o[g], n[g])}`); if (o.amps && n.amps && o.amps !== n.amps) parts.push(`${t.diaryAmps}: ${turn(`${this.num(o.amps, 0)} A`, `${this.num(n.amps, 0)} A`)}`); return parts.join(", "); }
      if (e.kind === "eebus") return e.new === "not_paired" ? e.old : e.new;
      return ["firmware", "wifi", "wifi_ip", "lan_ip"].includes(e.kind) ? turn(val(e.old), val(e.new)) : "";
    };
    const when = e => e.end === undefined ? clock(e.at) : e.open ? t.diaryFrom(clock(e.at)) : `${clock(e.at)}–${day(e.at) === day(e.end) ? "" : `${day(e.end)} `}${clock(e.end)}`, list = this._older ? all : all.slice(0, 8);
    return frame(`<div class="split"><div><span class="label">${d.since > from ? t.diarySince(esc(day(d.since))) : t.diaryDays}</span><div class="sums"><div><b class="num">${out.length}</b><span>${t.diaryOut(out.length)}</span></div>${out.length ? `<div><b class="num">${long(down)}</b><span>${t.diaryDown}</span></div>` : ""}</div></div>
      <div>${all.length ? `<ul class="trips" aria-label="${t.diary}">${list.map(e => `<li data-key="${e.at}${e.kind}"><span><b>${esc(day(e.at))}</b><small class="num">${esc(when(e))}</small></span><span><b class="${e.open ? "bad" : ""}">${say(e)}</b><small class="num">${esc(more(e))}</small></span></li>`).join("")}</ul>` : `<p>${t.diaryNone}</p>`}
      ${all.length > 8 ? `<button class="link" data-older>${this._older ? t.diaryLess : t.diaryMore(all.length - 8)}</button>` : ""}</div></div>`);
  }
  // Money of the charging log. Each session is rounded, so that the rows add up to the sum.
  _money(currency) {
    const f = new Intl.NumberFormat(this._hass.language, { style: "currency", currency: currency || "EUR" }), n = 10 ** f.resolvedOptions().maximumFractionDigits;
    return { digits: Math.log10(n), say: v => f.format(v), cost: s => Math.round((s.kwh * s.price + Number.EPSILON) * n) / n };
  }
  // The finished sessions of the chosen month, for the printed report and the CSV file.
  _monthly(b) {
    const l = this._logs[b.id], tz = this._hass.config && this._hass.config.time_zone, ym = new Intl.DateTimeFormat("en-CA", { year: "numeric", month: "2-digit", ...(tz ? { timeZone: tz } : {}) });
    const of = s => { const p = Object.fromEntries(ym.formatToParts(s.start * 1000).map(x => [x.type, x.value])); return `${p.year}-${p.month}`; };
    return { month: this._month, currency: l.currency || "EUR", list: l.sessions.filter(s => of(s) === this._month), open: !!l.open && of(l.open) === this._month, zone: tz ? { timeZone: tz } : {} };
  }
  _report(kind) {
    const b = this._box; if (!b || !(this._logs[b.id] || {}).sessions) return;
    const m = this._monthly(b); if (!m.list.length) return;
    if (kind === "csv") this._save(`${this.t.report} ${b.name} ${m.month}.csv`.replace(/[\\/:*?"<>|]/g, "-"), this._csv(b, m)); else this._print(this._paper(b, m));
  }
  // German spreadsheets expect a semicolon and a decimal comma, others the opposite.
  _csv(b, { list, currency, zone }) {
    const c = this.t.reportCols, de = (this._hass.language || "").startsWith("de"), sep = de ? ";" : ",", money = this._money(currency), n = (v, d) => { const x = v.toFixed(d); return de ? x.replace(".", ",") : x; };
    const text = v => { const x = String(v); return `"${(/^[=+\-@\t\r]/.test(x) ? `'${x}` : x).replace(/"/g, '""')}"`; };  // a name must not run as a formula
    const at = x => { const p = Object.fromEntries(new Intl.DateTimeFormat("en-CA", { year: "numeric", month: "2-digit", day: "2-digit", hour: "2-digit", minute: "2-digit", hourCycle: "h23", ...zone }).formatToParts(x * 1000).map(y => [y.type, y.value])); return `${p.year}-${p.month}-${p.day} ${p.hour}:${p.minute}`; };
    const head = [c.box, c.start, c.end, c.minutes, c.vehicle, c.kwh, `${c.price} (${currency})`, `${c.cost} (${currency})`].map(text);
    const est = list.some(s => s.est); if (est) head.push(text(this.t.estCol));
    const rows = list.map(s => [text(b.name), at(s.start), at(s.end), Math.max(1, Math.round((s.end - s.start) / 60)), text(s.vehicle || ""), n(s.kwh, 3), s.price === undefined ? "" : n(s.price, 5).replace(/0{1,3}$/, ""), s.price === undefined ? "" : n(money.cost(s), money.digits), ...(est ? [s.est ? "x" : ""] : [])]);
    return `\ufeff${[head, ...rows].map(r => r.join(sep)).join("\r\n")}\r\n`;
  }
  _paper(b, { month, list, currency, open, zone }) {
    const t = this.t, c = t.reportCols, lang = this._hass.language, money = this._money(currency), paid = list.filter(s => s.price !== undefined), none = list.length - paid.length, cars = list.some(s => s.vehicle);
    const name = new Date(`${month}-15T12:00:00Z`).toLocaleDateString(lang, { month: "long", year: "numeric" }), at = x => new Date(x * 1000).toLocaleString(lang, { day: "2-digit", month: "2-digit", year: "numeric", hour: "2-digit", minute: "2-digit", ...zone });
    const day = x => new Date(x * 1000).toLocaleDateString(lang, zone), until = s => day(s.start) === day(s.end) ? new Date(s.end * 1000).toLocaleTimeString(lang, { hour: "2-digit", minute: "2-digit", ...zone }) : at(s.end);
    const price = s => s.price === undefined ? "–" : new Intl.NumberFormat(lang, { style: "currency", currency, maximumFractionDigits: 5 }).format(s.price), last = s => { const x = Math.max(1, Math.round((s.end - s.start) / 60)); return t.minutes(Math.floor(x / 60), x % 60); };
    const row = (x, tag) => `<tr>${x.map(([v, num, span]) => `<${tag}${num ? ' class="n"' : ""}${span ? ` colspan="${span}"` : ""}>${esc(v)}</${tag}>`).join("")}</tr>`, cells = (...x) => x.filter(Boolean), kwh = list.reduce((x, s) => x + Math.round(s.kwh * 100), 0) / 100;
    return `<!doctype html><html lang="${esc(lang)}"><head><meta charset="utf-8"><title>${esc(`${t.report} ${b.name} ${month}`)}</title><style>
      @page { size: A4; margin: 18mm 15mm; } body { margin: 0; color: #111; background: #fff; font: 10pt/1.4 system-ui, sans-serif; } h1 { margin: 0; font-size: 18pt; } p { margin: 2pt 0 0; } table { width: 100%; margin: 16pt 0; border-collapse: collapse; }
      th, td { padding: 5pt 6pt; border-bottom: .5pt solid #bbb; text-align: left; vertical-align: top; overflow-wrap: anywhere; } th:first-child, td:first-child { padding-left: 0; } td:nth-child(-n+2) { white-space: nowrap; } .n { text-align: right; white-space: nowrap; font-variant-numeric: tabular-nums; } tr { break-inside: avoid; } thead th { border-bottom: 1pt solid #111; } tbody.sum td { border: 0; border-top: 1pt solid #111; font-weight: 700; } small { color: #555; font-size: 8.5pt; }</style></head><body>
      <h1>${esc(`${t.report} ${name}`)}</h1><p>${esc(b.name)}</p><p><small>${esc(t.reportMade(new Date().toLocaleDateString(lang, { day: "2-digit", month: "2-digit", year: "numeric", ...zone })))}</small></p>
      <table><thead>${row(cells([c.start], [c.end], [c.time, 1], cars && [c.vehicle], [c.kwh, 1], paid.length && [c.price, 1], paid.length && [c.cost, 1]), "th")}</thead>
      <tbody>${list.map(s => row(cells([at(s.start)], [until(s)], [last(s), 1], cars && [s.vehicle || "–"], [`${s.est ? "≈ " : ""}${this.num(s.kwh, 2)}`, 1], paid.length && [price(s), 1], paid.length && [s.price === undefined ? "–" : money.say(money.cost(s)), 1]), "td")).join("")}</tbody>
      <tbody class="sum">${row(cells([`${c.sum}: ${list.length} ${list.length === 1 ? t.reportOne : t.logCount}`, 0, cars ? 4 : 3], [this.num(kwh, 2), 1], paid.length && [""], paid.length && [money.say(paid.reduce((x, s) => x + money.cost(s), 0)), 1]), "td")}</tbody></table>
      ${paid.length && none ? `<p>${esc(t.logPartly(none))}</p>` : ""}${open ? `<p>${esc(t.reportOpen)}</p>` : ""}${list.some(s => s.est) ? `<p>${esc(t.estNote)}</p>` : ""}<p><small>${esc(t.reportNote)}</small></p></body></html>`;
  }
  // The receipt for the employer of a company car driver. What is typed is kept for this user of Home Assistant only.
  async _billOpen() {
    if (this._bill) { this._bill = null; this._render(); return; }
    const e = this._bill = { vehicle: "*", rate: "flat", data: {}, errors: {} };
    try { const r = await this._hass.callWS({ type: "frontend/get_user_data", key: BILL_KEY }); if (r && r.value) { e.data = r.value; e.rate = r.value.rate === "own" ? "own" : "flat"; e.vehicle = r.value.vehicle || "*"; } } catch (_) { /* starts empty */ }
    if (this._bill === e) this._render();
  }
  _billYear(e) { const year = +this._month.slice(0, 4), may = year >= 2026 && year <= 2030; return { year, may, rate: may ? e.rate : "own" }; }  // what the letter of the ministry covers
  _billList(b, e) { const list = this._monthly(b).list; return e.vehicle === "*" ? list : list.filter(s => (s.vehicle || "") === e.vehicle.slice(1)); }
  _billForm(b) {
    const t = this.t, e = this._bill, d = e.data, { year, may, rate } = this._billYear(e), cars = [...new Set(this._monthly(b).list.map(s => s.vehicle || ""))].sort(); if (e.vehicle !== "*" && !cars.includes(e.vehicle.slice(1))) e.vehicle = "*";
    const text = v => v ? String(v).replace(".", this.num(1.5, 1).charAt(1)) : "", flat = FLAT[year], est = this._billList(b, e).filter(s => s.est).length, eur = v => new Intl.NumberFormat(this._hass.language, { style: "currency", currency: "EUR" }).format(v);
    return `<form class="edit bill" data-key="bill" data-form="_billSubmit" novalidate><p>${t.billText}</p>
      <label class="f" data-key="car"><span>${t.billCar}</span><select data-car><option value="*">${t.billAll}</option>${cars.length > 1 || cars[0] ? cars.map(c => `<option value="=${esc(c)}">${esc(c || t.billNoCar)}</option>`).join("") : ""}</select></label>
      ${may ? `<div class="f" data-key="rate"><span>${t.billRate}</span><div class="seg" role="group" aria-label="${t.billRate}">${["flat", "own"].map(k => `<button type="button" data-act="${k}" aria-pressed="${k === rate}">${t.billRates[k]}</button>`).join("")}</div>${rate === "flat" && flat ? `<small>${esc(t.billFlat(year, eur(flat)))}</small>` : ""}</div>` : ""}
      ${rate === "own" ? this._field(e, "own", t.billOwn, "decimal", text(d.own), t.billOwnHint) : flat ? "" : this._field(e, "flat", t.billFlatAsk(year), "decimal", text((d.flat || {})[year]), t.billFlatHint(year))}
      <div class="four" data-key="who">${this._field(e, "name", t.billName, "text", d.name || "")}${this._field(e, "plate", t.billPlate, "text", d.plate || "")}${this._field(e, "meter", t.billMeter, "text", d.meter || "")}</div><small class="say" data-key="free">${t.billMeterHint}</small>
      ${est ? `<div class="ask" data-key="est">${I.alert}<p>${t.billEst(est)}</p></div>` : ""}<p class="hint" data-key="note">${t.billNote}</p>
      <div class="acts" data-key="acts"><button type="button" class="btn" data-act="billclose">${t.cancel}</button><button class="btn go">${t.billPrint}</button></div></form>`;
  }
  _billSubmit(form) {
    const e = this._bill, b = this._box, { year, rate } = this._billYear(e), f = form.elements, field = rate === "own" ? f.own : f.flat, price = field ? this._decimal(field.value, 0.0001, 100) : FLAT[year];
    e.errors = price === null ? { [rate]: "bad_price" } : {}; if (price === null) { this._render(); field.focus(); return; }
    const list = this._billList(b, e); if (!list.length) { this._toast(this.t.billEmpty); return; }
    const who = Object.fromEntries(["name", "plate", "meter"].map(k => [k, f[k].value.trim().slice(0, 80)]));
    e.data = { ...e.data, ...who, rate: e.rate, vehicle: e.vehicle, ...(rate === "own" ? { own: price } : field ? { flat: { ...e.data.flat, [year]: price } } : {}) };
    this._hass.callWS({ type: "frontend/set_user_data", key: BILL_KEY, value: e.data }).catch(err => this._toast(this._why(err)));
    this._print(this._billPaper(b, { ...this._monthly(b), list }, { ...who, rate, year, price, car: e.vehicle === "*" ? "" : e.vehicle.slice(1) })); this._render();
  }
  _billPaper(b, { month, list, zone }, { name, plate, meter, rate, year, price, car }) {
    const t = this.t, c = t.reportCols, lang = this._hass.language, at = x => new Date(x * 1000).toLocaleString(lang, { day: "2-digit", month: "2-digit", year: "numeric", hour: "2-digit", minute: "2-digit", ...zone }), cars = !car && list.some(s => s.vehicle), est = list.filter(s => s.est).length;
    const cents = list.reduce((x, s) => x + Math.round(s.kwh * 100), 0), eur = (v, d = 2) => new Intl.NumberFormat(lang, { style: "currency", currency: "EUR", maximumFractionDigits: d }).format(v), sum = Math.round(+(cents * price).toFixed(6)) / 100;
    const period = new Date(`${month}-15T12:00:00Z`).toLocaleDateString(lang, { month: "long", year: "numeric" }), facts = [[t.billMonth, period], [t.billName, name], [t.billCar, car], [t.billPlate, plate], [t.billSpot, b.name], [t.billMeter, meter]].filter(x => x[1]);
    return `<!doctype html><html lang="${esc(lang)}"><head><meta charset="utf-8"><title>${esc(`${t.bill} ${month}`)}</title><style>
      @page { size: A4; margin: 18mm 15mm; } body { margin: 0; color: #111; background: #fff; font: 10pt/1.4 system-ui, sans-serif; } h1 { margin: 0 0 12pt; font-size: 16pt; } p { margin: 4pt 0 0; } table { width: 100%; margin: 14pt 0; border-collapse: collapse; }
      th, td { padding: 4.5pt 6pt; border-bottom: .5pt solid #bbb; text-align: left; vertical-align: top; overflow-wrap: anywhere; } th:first-child, td:first-child { padding-left: 0; } .n { text-align: right; white-space: nowrap; font-variant-numeric: tabular-nums; } tr { break-inside: avoid; } thead th { border-bottom: 1pt solid #111; }
      .facts { width: auto; margin: 0; } .facts td { border: 0; padding: 1.5pt 18pt 1.5pt 0; } .sum { break-inside: avoid; } .sum table { width: auto; margin: 0 0 6pt auto; } .sum td { border: 0; padding-right: 0; padding-left: 24pt; } .sum tr:last-child td { border-top: 1pt solid #111; font-weight: 700; font-size: 12pt; } small { color: #555; font-size: 8.5pt; } .sign { display: flex; gap: 30pt; margin-top: 44pt; break-inside: avoid; } .sign span { border-top: .5pt solid #111; padding-top: 3pt; flex: 1; font-size: 8.5pt; } .sign span + span { flex: 2; }</style></head><body>
      <h1>${esc(t.billTitle)}</h1><table class="facts">${facts.map(([k, v]) => `<tr><td>${esc(k)}</td><td><b>${esc(v)}</b></td></tr>`).join("")}</table>
      <table><thead><tr><th>${esc(c.start)}</th><th>${esc(c.end)}</th>${cars ? `<th>${esc(c.vehicle)}</th>` : ""}<th class="n">${esc(c.kwh)}</th></tr></thead><tbody>${list.map(s => `<tr><td>${esc(at(s.start))}</td><td>${esc(at(s.end))}</td>${cars ? `<td>${esc(s.vehicle || "–")}</td>` : ""}<td class="n">${s.est ? "≈ " : ""}${this.num(s.kwh, 2)}</td></tr>`).join("")}</tbody></table>
      <div class="sum"><table><tr><td>${esc(t.billKwh)}</td><td class="n">${this.num(cents / 100, 2)} kWh</td></tr><tr><td>${esc(t.billPrice)}</td><td class="n">${esc(eur(price, 5))}</td></tr><tr><td>${esc(t.billSum)}</td><td class="n">${esc(eur(sum))}</td></tr></table></div>
      <p>${esc(t.billBy[rate](year))}</p>${est ? `<p>${esc(t.estNote)}</p>` : ""}<p><small>${esc(t.billSource)}</small></p><div class="sign"><span>${esc(t.billSign[0])}</span><span>${esc(t.billSign[1])}</span></div></body></html>`;
  }
  _save(name, text) {
    const a = document.createElement("a"), url = URL.createObjectURL(new Blob([text], { type: "text/csv;charset=utf-8" })); a.href = url; a.download = name;
    document.body.append(a); a.click(); a.remove(); setTimeout(() => URL.revokeObjectURL(url), 60000);
  }
  // Prints from a hidden frame, so that only the report is on the paper.
  _print(html) {
    if (this._sheet) this._sheet.remove();
    const f = this._sheet = document.createElement("iframe"); f.setAttribute("aria-hidden", "true"); f.tabIndex = -1; f.style.cssText = "position:fixed;right:0;bottom:0;width:0;height:0;border:0;visibility:hidden";
    f.onload = () => { try { f.contentWindow.focus(); f.contentWindow.print(); } catch (_) { this._toast(this.t.failed); } }; f.srcdoc = html; document.body.append(f);
  }
  // The charging sessions of one month with their sum. A session counts to the month it began in.
  _log(b, brief) {  // brief: only the latest ones, below the wallbox
    const t = this.t, h = this._hass, lang = h.language, l = this._logs[b.id], zone = h.config && h.config.time_zone ? { timeZone: h.config.time_zone } : {}, frame = x => `<section class="card log ${!brief && this._bill ? "tall" : ""}" data-key="log"><div class="c-head"><h2>${brief ? t.logLast : t.log}</h2>${x}</section>`;
    if (brief && !(l && !l.failed && (l.open || l.sessions.length))) return "";
    if (!b.links.charge_power && !b.own) return frame(`</div><p>${t.logLink}</p>${this._admin() && b.entry ? `<button class="link" data-set="values" data-go data-box-id="${esc(b.id)}">${t.valuesChange}</button>` : ""}`);
    if (!l || l.failed) return frame(`</div><p>${l ? t.logFail : t.loading}</p>`);
    const all = [...l.sessions, ...(l.open ? [{ ...l.open, now: true, ...(l.price === null ? {} : { price: l.price }) }] : [])].reverse(); if (!all.length) return frame(`</div><p>${b.blind ? t.ownMeter : t.logNone}</p>`);
    const ym = new Intl.DateTimeFormat("en-CA", { year: "numeric", month: "2-digit", ...zone }), of = s => { const p = Object.fromEntries(ym.formatToParts(s.start * 1000).map(x => [x.type, x.value])); return `${p.year}-${p.month}`; };
    const months = [...new Set(all.map(of))]; if (!months.includes(this._month)) this._month = months[0]; const month = brief ? months[0] : this._month;
    const list = all.filter(s => of(s) === month), done = list.filter(s => !s.now), kwh = list.reduce((x, s) => x + s.kwh, 0), paid = list.filter(s => s.price !== undefined), money = this._money(l.currency);
    const name = m => new Date(`${m}-15T12:00:00Z`).toLocaleDateString(lang, { month: "long", year: "numeric" }), day = s => new Date(s.start * 1000).toLocaleDateString(lang, { weekday: "short", day: "numeric", month: "numeric", ...zone }), clock = x => new Date(x * 1000).toLocaleTimeString(lang, { hour: "2-digit", minute: "2-digit", ...zone });
    const last = s => { const m = Math.max(1, Math.round((s.end - s.start) / 60)); return t.minutes(Math.floor(m / 60), m % 60); }, none = done.filter(s => s.price === undefined).length;
    return frame(`${brief ? `<button class="link" data-tab="history">${t.logAll}</button>` : `<label class="row bare"><select data-month aria-label="${t.logMonth}">${months.map(m => `<option value="${m}">${esc(name(m))}</option>`).join("")}</select></label>`}</div>
      <div class="split"><div>${brief ? `<span class="label">${esc(name(month))}</span>` : ""}<div class="sums ${brief ? "list" : ""}"><div><b class="num">${this.num(kwh, 1)} kWh</b><span>${t.logSum}</span></div><div><b class="num">${list.length}</b><span>${t.logCount}</span></div>${paid.length ? `<div><b class="num">${esc(money.say(paid.reduce((x, s) => x + money.cost(s), 0)))}</b><span>${t.logCost}</span></div>` : ""}</div>
      ${paid.length && none ? `<p class="hint">${t.logPartly(none)}</p>` : ""}${!brief && done.length ? `<div class="reports"><button class="link" data-report="print">${t.reportPrint}</button><button class="link" data-report="csv">${t.reportCsv}</button>${l.currency === "EUR" ? `<button class="link" data-act="bill" aria-expanded="${!!this._bill}">${t.bill}</button>` : ""}</div>${this._bill && l.currency === "EUR" ? this._billForm(b) : ""}` : ""}${list.some(s => s.est) ? `<p class="hint">${t.estNote}</p>` : ""}</div>
      <ul class="trips ${brief ? "brief" : ""}" ${brief ? "" : 'tabindex="0"'} aria-label="${t.log}">${(brief ? all.slice(0, 3) : list).map(s => `<li data-key="${s.start}"><span><b>${esc(day(s))}</b><small class="num">${s.now ? `${t.logNow(esc(clock(s.start)))}` : `${esc(clock(s.start))}–${esc(clock(s.end))}`}, ${last(s)}</small></span><span class="who">${esc(s.vehicle || "")}${s.soc !== undefined ? `<small class="num">${t.soc} ${this.num(s.soc, 0)} %</small>` : ""}</span><span class="much"><b class="num" ${s.est ? `title="${t.est}"` : ""}>${s.est ? "≈ " : ""}${this.num(s.kwh, 1)} kWh</b>${s.price !== undefined ? `<small class="num">${esc(money.say(money.cost(s)))}</small>` : ""}</span>${this._admin() && !brief ? s.now ? "<i></i>" : `<button class="link ${this._sure === `log${s.start}` ? "sure" : ""}" data-drop="${s.start}" aria-label="${esc(t.logDeleteOf(day(s)))}">${this._sure === `log${s.start}` ? t.logSure : t.logDelete}</button>` : ""}</li>`).join("")}</ul></div>`);
  }
  // the highest value per slot; a value holds until the next one, an unavailable wallbox leaves a gap
  _slots(rows, n) {
    const { start, end } = this._hist, step = (end - start) / n, out = Array(n).fill(null);
    const pts = (rows || []).map(p => [((p.lu ?? p.lc) * 1000) || Date.parse(p.last_updated || p.last_changed), parseFloat(p.s ?? p.state)]);
    pts.forEach(([at, v], i) => {
      if (!Number.isFinite(v)) return;
      const until = i + 1 < pts.length ? pts[i + 1][0] : end;
      for (let s = clamp(Math.floor((at - start) / step), 0, n - 1); s < n && start + s * step < until; s++) out[s] = out[s] === null ? v : Math.max(out[s], v);
    });
    return out;
  }
  _pick(boxes, box) {
    const t = this.t, bad = b => !b.online || b.alerts.length || b.twin || b.misfit.length || this._hems(b) === "disconnected";
    return boxes.length > 1 ? `<div class="seg" role="group" aria-label="${t.box}">${boxes.map(b => `<button data-box="${b.id}" aria-pressed="${b === box}">${esc(b.name)}${bad(b) ? `<i class="lamp bad" role="img" aria-label="${esc(t.check(b.name))}"></i>` : ""}</button>`).join("")}</div>` : `<h2 class="label">${esc(box.name)}</h2>`;
  }
  _history(boxes, box) {
    const t = this.t, h = this._hist && this._hist.key === this._key() ? this._hist : null;
    const pick = this._pick(boxes, box);
    let plot = `<p>${!h || h.loading ? t.loading : t.noHist}</p>`, legend = "";
    if (h && h.rows) {
      const full = Math.min(this.clientWidth || 800, 1400) - 32, W = Math.max(260, (full >= WIDE ? (full - 20) * .58 : full) - 64), H = W < 500 ? 240 : full >= WIDE ? 400 : 340, L = 38, B = 26, T = 10, n = Math.min(360, Math.floor(W / 2));
      const data = box.meters.map(id => this._slots(h.rows[id], n)), all = data.flat().filter(v => v !== null);
      if (!all.length) plot = `<p>${t.noData}</p>`;
      else {
        const top = Math.max(1, ...all), low = Math.min(0, ...all), raw = (top - low) / 4, mag = 10 ** Math.floor(Math.log10(raw)), step = [1, 2, 2.5, 5, 10].map(m => m * mag).find(s => s >= raw);
        const lo = Math.floor(low / step) * step, hi = Math.ceil(top / step) * step, X = i => L + (i + 0.5) / n * (W - L - 6), Y = v => T + (hi - v) / (hi - lo) * (H - T - B);
        const grid = []; for (let v = lo; v <= hi + step / 100; v += step) grid.push(`<path class="grid" d="M${L} ${Y(v).toFixed(1)}H${W - 6}"/><text x="${L - 6}" y="${(Y(v) + 4).toFixed(1)}" text-anchor="end">${this.num(v, step % 1 ? 1 : 0)}</text>`);
        const long = this._range === "d7", when = (ms, full) => new Date(ms).toLocaleString(this._hass.language, { ...(long || full ? { weekday: "short" } : {}), ...(long && !full ? {} : { hour: "2-digit", minute: "2-digit" }), ...(this._hass.config && this._hass.config.time_zone ? { timeZone: this._hass.config.time_zone } : {}) });
        const time = i => h.start + (i + 0.5) / n * (h.end - h.start), hour = 3600000, every = long ? 24 : (this._range === "h6" ? 1 : 3) * (W < 500 ? 2 : 1);
        const clock = new Intl.DateTimeFormat("en-GB", { hour: "2-digit", hourCycle: "h23", ...(this._hass.config && this._hass.config.time_zone ? { timeZone: this._hass.config.time_zone } : {}) });
        const xs = []; for (let ms = Math.ceil(h.start / hour) * hour; ms < h.end; ms += hour) {  // full hours, or midnights for 7 days
          const x = L + (ms - h.start) / (h.end - h.start) * (W - L - 6); if (+clock.format(ms) % every || x < L + 16 || x > W - 22) continue;
          xs.push(`<path class="grid" d="M${x.toFixed(1)} ${T}V${H - B}"/><text x="${x.toFixed(1)}" y="${H - 6}" text-anchor="middle">${when(ms)}</text>`);
        }
        const lines = data.map((d, i) => { let p = "", pen = false; d.forEach((v, k) => { if (v === null) { pen = false; return; } p += `${pen ? "L" : "M"}${X(k).toFixed(1)} ${Y(v).toFixed(1)}${pen ? "" : "h.01"}`; pen = true; }); return `<path d="${p}" fill="none" stroke="var(--p${i + 1})" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"/>`; });
        const at = this._at == null ? null : clamp(Math.floor(((this._at * W) - L) / (W - L - 6) * n), 0, n - 1);
        plot = `<svg viewBox="0 0 ${W} ${H}" style="height:${H}px" preserveAspectRatio="none" role="img" aria-label="${box.byLink ? t.currents : t.current}">${grid.join("")}${xs.join("")}${lines.join("")}${at === null ? "" : `<path class="cur" d="M${X(at).toFixed(1)} ${T}V${H - B}"/>`}</svg>`;
        const seen = d => { const v = at === null ? Math.max(...d.filter(x => x !== null)) : d[at]; return v === null || !Number.isFinite(v) ? "–" : this._amp(v); };
        legend = `<span class="num">${at === null ? t.peakShort : when(time(at), true)}</span>` + data.map((d, i) => `<span><i style="background:var(--p${i + 1})"></i>L${i + 1} <b class="num">${seen(d)}</b></span>`).join("");
      }
    }
    if (!box.meters) return `<div class="bar">${pick}</div>${box.links.charge_power || box.own ? this._log(box) : ""}${this._diary(box)}`;
    return `<div class="bar">${pick}<div class="seg" role="group">${Object.keys(RANGES).map(r => `<button data-range="${r}" aria-pressed="${r === this._range}">${t[r]}</button>`).join("")}</div></div>
      <div class="hist"><section class="card"><h2 class="label" style="margin:0">${box.byLink ? t.currents : t.current}</h2><div class="legend">${legend}</div><div class="plot">${plot}</div><p class="hint" style="margin-top:10px">${t.peak}</p></section>${this._log(box)}</div>${this._diary(box)}`;
  }
  _hover(e) {
    const svg = e.target.closest && e.target.closest(".plot svg"); if (!svg) return;
    const r = svg.getBoundingClientRect(); this._at = (e.clientX - r.left) / r.width; this._render();
  }

  // ---------- settings ----------
  // a row with the current state and the button that opens the setup below it
  _row(b, kind, label, now, { e, bad, off, icon } = {}) {
    return `<button class="row set" data-set="${kind}" aria-expanded="${!!e}" ${(e ? e.busy : off || (this._edit && this._edit.busy)) ? "disabled" : ""}><span>${label}</span>${bad ? "" : `<b class="num">${esc(now)}</b>`}${off && !e ? "" : I.more}${bad ? `<small class="bad">${esc(now)}</small>` : ""}</button>`;
  }
  _setup(b, kind, key) {
    if (!["wifi", "eebus", "values"].includes(kind)) return this._setupMore(b, kind, key);
    const t = this.t, values = kind === "values", s = b.st(key), e = this._edit && this._edit.kind === kind && this._edit.id === b.id ? this._edit : null; if ((!s && !values) || !this._admin() || !b.entry) return "";
    const has = LINKS.filter(k => b.saved[k]).length, bad = values && (b.misfit.length || b.twin);
    const link = kind === "eebus" && this._hems(b);
    const now = !values ? `${this._text(s)}${link ? `, ${link === "connected" ? t.hemsUp : t.hemsDown}` : ""}` : b.misfit.length ? b.misfit.map(k => this._misfit(k, b.links[k])).join(" ") : b.twin ? t.twin(b.twin.name) : has ? t.linkedAll(has) : t.valuesNone;
    return `${this._row(b, kind, t[kind], now, { e, bad, off: !b.online && !values })}
      ${e ? `<div class="edit" data-key="${kind}-${b.id}">${values ? this._valuesForm(e) : kind === "wifi" ? this._wifi(e) : this._eebus(b, e)}</div>` : ""}`;
  }
  // Rows for what belongs to Home Assistant and not to an entity of the wallbox.
  _setupOwn(b, kind) {
    const t = this.t, e = this._edit && this._edit.kind === kind && this._edit.id === b.id ? this._edit : null; if (!this._admin() || !b.entry) return "";
    const log = this._logs[b.id] || {}, notes = this._notes[b.id], auto = (this._diaries[b.id] || {}).auto_restart;
    if (kind === "restart" && !e && (!auto || (auto === "off" && (!b.st("eebus_connection") || (b.st("eebus") || {}).state === "not_paired")))) return "";  // only for those with an energy manager
    const now = kind === "price" && ((this._ctrl[b.id] || {}).plan || {}).tariff ? t.tariff : kind === "price" ? (log.price === undefined ? "" : log.price === null ? t.priceNone : `${new Intl.NumberFormat(this._hass.language, { style: "currency", currency: log.currency || "EUR", maximumFractionDigits: 5 }).format(log.price)}/kWh`) : kind === "notify" && typeof notes === "number" ? t.notesOn(notes) : kind === "restart" ? { on: t.restartOn, off: t.restartOff, changed: t.restartChanged }[auto] || "" : "";
    return `${this._row(b, kind, t[kind], now, { e, bad: kind === "restart" && auto === "changed", off: kind === "password" && !b.online })}
      ${e ? `<div class="edit" data-key="${kind}-${b.id}">${kind === "password" ? this._password(e) : kind === "restart" ? this._restart(b, e) : e.info ? kind === "notify" ? this._notify(b, e) : this._price(e) : e.busy ? this._busy(e.busy) : `<p class="bad" role="alert">${esc(e.fail || "")}</p>`}</div>` : ""}`;
  }
  _password(e) {
    const t = this.t; if (e.note) return `<p role="status" data-key="note">${e.note}</p><div class="acts" data-key="end"><button class="btn go" data-do="close">${t.done}</button></div>`;
    return this._steps(e, `${this._field(e, "new_password", t.newPassword, "password", "", t.passwordRule)}${this._field(e, "repeat", t.repeat, "password", "")}`, t.passwordAsk, t.passwordDo);
  }
  _price(e) {
    const t = this.t, p = e.info.price, dis = e.busy ? "disabled" : "";
    const list = e.info.tariffs, now = e.info.tariff, gone = now && !list.some(x => x.id === now) ? [{ id: now, name: now }] : [], pick = list.length || now;
    return `<form data-key="form" novalidate>${pick ? `<label class="f" data-key="tariff"><span>${t.tariff}</span><select name="tariff" ${dis}>${[{ id: "", name: t.tariffNone }, ...list, ...gone].map(x => `<option value="${esc(x.id)}" ${x.id === now ? "selected" : ""}>${esc(x.name)}</option>`).join("")}</select><small>${t.tariffHint}</small></label>` : `<p data-key="tariff">${t.tariffMissing}</p>`}${this._field(e, "price", t.priceLabel(esc(e.info.currency || "EUR")), "decimal", p === null ? "" : String(p).replace(".", this.num(1.5, 1).charAt(1)), now ? t.tariffFix : t.priceHint)}${e.fail ? `<p class="bad" role="alert">${esc(e.fail)}</p>` : ""}
      <div class="acts" data-key="acts"><button type="button" class="btn" data-do="close" ${dis}>${t.cancel}</button><button class="btn go" ${dis}>${t.save}</button></div></form>`;
  }
  _notify(b, e) {
    const t = this.t, i = e.info, dis = e.busy ? "disabled" : "", gone = i.to && !i.devices.includes(i.to) ? [i.to] : [], label = d => d.replace(/^mobile_app_/, "").replace(/_/g, " ");
    return `${Object.entries(t.notes).map(([k, [title, text]]) => `<div class="flag" data-key="${k}"><span><b id="f-${k}">${title}</b><small>${k === "done" && !b.links.charge_power ? t.notifyNeeds : text}</small></span><button class="sw" role="switch" data-flag="${k}" aria-checked="${i[k]}" aria-labelledby="f-${k}" ${dis}><i></i></button></div>`).join("")}
      <label class="f" data-key="to"><span>${t.notifyTo}</span><select data-to ${dis}><option value="">${t.notifyHere}</option>${[...i.devices, ...gone].map(d => `<option value="${esc(d)}">${esc(label(d))}</option>`).join("")}</select><small>${t.notifyHint}</small></label>
      ${e.said ? `<p role="status" data-key="said">${e.said}</p>` : ""}${e.fail ? `<p class="bad" role="alert" data-key="fail">${esc(e.fail)}</p>` : ""}
      <div class="acts" data-key="acts"><button class="btn first" data-do="test" ${dis}>${t.notifyTest}</button><button class="btn" data-do="close" ${dis}>${t.cancel}</button><button class="btn go" data-do="notify" ${dis}>${t.save}</button></div>`;
  }
  _restart(b, e) {
    const t = this.t, i = e.info, dis = e.busy ? "disabled" : "", id = b.links.charge_power, s = this._hass.states[id], name = (s && s.attributes.friendly_name) || id;
    const flag = (k, text) => `<div class="flag" data-key="${k}"><span><b id="f-${k}">${t.restartFlags[k][0]}</b><small>${text}</small></span><button class="sw" role="switch" data-flag="${k}" aria-checked="${i[k]}" aria-labelledby="f-${k}" ${dis}><i></i></button></div>`;
    const end = x => `<div class="acts" data-key="acts"><button class="btn" data-do="close" ${dis}>${t.cancel}</button>${x}</div>`;
    if (((this._hass.entities || {})[id] || {}).platform === ELLI && !i.on) return `<p data-key="cloud">${t.restartCloud}</p>${end("")}`;
    if (!id && !i.on) return `<p data-key="needs">${t.restartNeeds}</p>${end(`<button class="btn go" data-set="values" data-go>${t.valuesDo}</button>`)}`;
    return `${flag("on", t.restartFlags.on[1])}${i.on ? flag("own", t.restartFlags.own[1](esc(name))) : ""}<p class="hint" data-key="foot">${t.restartFoot}</p>
      ${e.fail ? `<p class="bad" role="alert" data-key="fail">${esc(e.fail)}</p>` : ""}${end(`<button class="btn go" data-do="restart" ${dis || (i.on && !i.own ? "disabled" : "")}>${t.save}</button>`)}`;
  }
  _setupMore(b, kind, key) {
    const t = this.t, s = b.st(key), e = this._edit && this._edit.kind === kind && this._edit.id === b.id ? this._edit : null; if (!s || !this._admin() || !b.entry) return "";
    const a = s.attributes, on = s.state === "enabled", bad = kind === "load" && b.alerts.length > 0;
    const now = bad ? b.alerts.map(k => t.alerts[k]).join(" ") : kind === "lan" && s.state === "disabled" ? t.lanNoCable : [this._text(s), kind === "lan" && a.ip_address, kind === "load" && a.building_limit ? t.upTo(this.num(a.building_limit, 0)) : "", kind === "hotspot" && on && (this._diaries[b.id] || {}).close_hotspot ? t.hotspotSelf : ""].filter(Boolean).join(", ");
    const can = kind === "lan" ? on : !DEAD.has(s.state);
    return `${this._row(b, kind, t[kind], now, { e, bad, off: !b.online || !can })}
      ${e ? `<div class="edit" data-key="${kind}-${b.id}">${kind === "lan" ? this._lan(e) : kind === "load" ? this._power(b, e) : kind === "hotspot" ? this._hotspot(b, e) : this._switch(b, e)}</div>` : ""}`;
  }
  _busy(text) { return `<div class="busy" data-key="busy" role="status"><i></i><p>${esc(text)}</p></div>`; }
  _field(e, name, label, type, value, hint = "") {
    const t = this.t, bad = e.errors || {};
    return `<label class="f" data-key="${name}"><span>${label}</span>${type === "password" ? `<span class="pw"><input name="${name}" type="${e.show ? "text" : type}" autocomplete="new-password" autocapitalize="off" spellcheck="false" aria-invalid="${!!bad[name]}"><button type="button" class="btn" data-do="show" aria-pressed="${!!e.show}">${e.show ? t.hide : t.show}</button></span>`
      : `<input name="${name}" type="text" ${type === "number" ? 'inputmode="numeric"' : type === "decimal" ? 'inputmode="decimal"' : ""} autocomplete="off" autocapitalize="off" autocorrect="off" spellcheck="false" value="${esc(value)}" aria-invalid="${!!bad[name]}">`}<small class="${bad[name] ? "bad" : ""}">${bad[name] ? t.err[bad[name]] : hint}</small></label>`;
  }
  _ipFields(e) {
    const t = this.t;
    return `<div class="f" data-key="mode"><span>${t.ipv4_mode}</span><div class="seg" role="group" aria-label="${t.ipv4_mode}">${["dhcp", "static"].map(m => `<button type="button" data-mode="${m}" aria-pressed="${m === e.mode}">${t[m]}</button>`).join("")}</div></div>
        <div class="f" data-key="fixed" ${e.mode === "static" ? "" : "hidden"}><div class="four">${IP_FIELDS.map(k => this._field(e, k, t[k], "text", e.ip[k] || "")).join("")}</div><small>${t.staticHint}</small></div>`;
  }
  _out(text, good) { const t = this.t; return `<p data-key="out" role="status" class="${good ? "" : "bad"}">${esc(text)}</p><div class="acts" data-key="end">${good ? "" : `<button class="btn" data-do="again">${t.retry}</button>`}<button class="btn go" data-do="close">${t.done}</button></div>`; }
  // The frame of a form with a question before the change. `go`: the button that does it, `risky`: in red.
  _steps(e, fields, ask, go, risky) {
    const t = this.t;
    return `<form data-key="form" novalidate><div data-key="wait" ${e.sent ? "" : "hidden"}>${this._busy(e.busy || "")}</div>
      <fieldset ${e.sure || e.busy ? "disabled" : ""} ${e.sent ? "hidden" : ""}>${fields}</fieldset>
      <div class="ask" data-key="ask" role="alert" ${e.sure && !e.sent ? "" : "hidden"}>${I.alert}<p>${e.sure ? ask : ""}</p></div>
      <p class="bad" data-key="fail" role="alert" ${e.fail ? "" : "hidden"}>${esc(e.fail || "")}</p>
      <div class="acts" data-key="acts" ${e.sent ? "hidden" : ""}><button type="button" class="btn" data-do="${e.sure ? "back" : "close"}" ${e.busy ? "disabled" : ""}>${e.sure ? t.back : t.cancel}</button><button class="btn ${e.sure && risky ? "sure" : "go"}" ${e.busy ? "disabled" : ""}>${e.sure ? go : t.next}</button></div></form>`;
  }
  _lan(e) {
    const t = this.t; if (e.out) return this._out(t.lanOut[e.out.outcome](e.out.host || e.host), e.out.outcome !== "unconfirmed");
    return this._steps(e, `${this._ipFields(e)}<small class="say" data-key="auto" ${e.mode === "dhcp" ? "" : "hidden"}>${t.lanAuto}</small>`, t.lanAsk, t.lanDo);
  }
  // It can be closed now, and by itself after every restart. If nothing else leads to the wallbox, it has to stay open.
  _hotspot(b, e) {
    const t = this.t, s = k => (b.st(k) || {}).state, on = s("hotspot") === "enabled", only = s("lan") !== "enabled" && ["disabled", "disconnected"].includes(s("wlan")), auto = (this._diaries[b.id] || {}).close_hotspot, [name, text] = t.hotspotAuto;
    if (e.busy) return this._busy(e.busy);
    if (e.note) return `<p role="status" data-key="note">${e.note}</p><div class="acts" data-key="end"><button class="btn go" data-do="close">${t.done}</button></div>`;
    if (!e.info && typeof auto === "boolean") e.info = { auto };
    const i = !only && e.info;
    return `<p data-key="say">${only ? t.hotspotOnly : t.hotspotAsk}</p>
      ${i ? `<div class="flag" data-key="auto"><span><b id="f-auto">${name}</b><small>${text}</small></span><button class="sw" role="switch" data-flag="auto" aria-checked="${i.auto}" aria-labelledby="f-auto"><i></i></button></div>` : ""}
      ${e.fail ? `<p class="bad" role="alert" data-key="fail">${esc(e.fail)}</p>` : ""}
      <div class="acts" data-key="acts">${on && !only ? `<button class="btn ${i ? "first" : "go"}" data-do="closeap">${t.hotspotNow}</button>` : ""}<button class="btn" data-do="close">${t.cancel}</button>${i ? `<button class="btn go" data-do="hotspotauto">${t.save}</button>` : ""}</div>`;
  }
  // The mobile network: what it means and one button.
  _switch(b, e) {
    const t = this.t, on = (b.st("cellular") || {}).state !== "disabled";
    if (e.busy) return this._busy(e.busy);
    if (e.note) return `<p role="status" data-key="note">${e.note}</p><div class="acts" data-key="end"><button class="btn go" data-do="close">${t.done}</button></div>`;
    return `<p data-key="say">${t[`${e.kind}${on ? "Off" : "On"}`]}</p>${e.fail ? `<p class="bad" role="alert" data-key="fail">${esc(e.fail)}</p>` : ""}
      <div class="acts" data-key="acts"><button class="btn" data-do="close">${t.cancel}</button><button class="btn go" data-do="${on ? "off" : "on"}">${on ? t.turnOff : t.turnOn}</button></div>`;
  }
  // The DIP switches as they stand in the housing, and what they mean. Only the values of own measuring coils can be changed here.
  _power(b, e) {
    const t = this.t, s = b.st("load_management"), a = s.attributes, amp = v => `${this.num(v, 0)} A`, invalid = s.state === "invalid";
    const dip = (name, text, bits = "") => { const on = [...bits].flatMap((x, i) => x === "1" ? [i + 1] : []).join(", ");
      return `<figure class="dip"><figcaption><b>${name}</b><small>${text}</small></figcaption><div class="bank" role="img" aria-label="${t.dipSay(name, on)}"><em>ON</em>${[...bits].map((x, i) => `<span class="${x === "1" ? "on" : ""}"><i></i>${i + 1}</span>`).join("")}</div></figure>`; };
    const max = k => { const v = b.val(k); return v === null ? t.notMeant : amp(v); };
    const rows = [...(invalid ? [] : [[t.coil, s.state === "custom" ? t.coilOwn : a.coil_model || t.coilNone], ...(a.turns_ratio ? [[t.ratio, `1 : ${a.turns_ratio}`]] : []), ...(a.rated_current ? [[t.rated, amp(a.rated_current)]] : []), [t.building, a.building_limit ? amp(a.building_limit) : t.noLimit], [`${t.maxCurrent}, ${t.phase3}`, max("max_current_3p")], [`${t.maxCurrent}, ${t.phase1}`, max("max_current_1p")]]), ...(b.st("ground_monitoring") ? [[t.ground, this._text(b.st("ground_monitoring"))]] : [])];
    const form = s.state === "custom" && e.form && !e.out, say = e.out && (e.out.outcome === "done" ? t.coilsDone : t.coilsUnsure);
    return `<p data-key="text">${t.powerText}</p>
      <div class="dips" data-key="dips">${dip(t.dipA, t.dipAText, a.dip_group_a)}${dip(t.dipB, t.dipBText, a.dip_group_b)}</div>
      <dl class="pairs" data-key="pairs">${rows.map(([l, v]) => `<div><dt>${l}</dt><dd class="num">${esc(v)}</dd></div>`).join("")}</dl>
      <p data-key="foot"><small>${t.dipFoot}</small></p>
      ${say ? `<p data-key="say" role="status">${say}</p>` : ""}
      ${form ? this._steps(e, `<div class="four">${this._field(e, "turns_ratio", t.ratioLabel, "number", a.turns_ratio ?? "", t.ratioHint)}${this._field(e, "max_current", t.ratedLabel, "number", a.rated_current ?? "", t.ratedHint)}</div>`, t.coilsAsk, t.coilsSave, true) : s.state === "custom" ? `<div class="acts" data-key="more"><button class="btn" data-do="form">${t.coilsDo}</button></div>` : ""}`;
  }
  // All parts of the form stay in place and are only hidden, so an update of the page never touches what is typed.
  _wifi(e) {
    const t = this.t;
    if (e.out) return this._out(t.out[e.out.outcome](e.name, e.out.host), ["connected", "moved"].includes(e.out.outcome));
    if (!e.nets) return e.busy ? this._busy(e.busy) : "";
    const field = (...a) => this._field(e, ...a);
    return `<form data-key="form" novalidate><div data-key="wait" ${e.sent || (e.busy && e.busy !== " ") ? "" : "hidden"}>${this._busy(e.busy || "")}</div>
      <fieldset ${e.sure || e.busy ? "disabled" : ""} ${e.sent ? "hidden" : ""}>
        <label class="f" data-key="net"><span>${t.network}</span><select data-net>${e.nets.map(n => `<option value="${esc(n.ssid)}">${esc(n.ssid)}${n.strength ? ` (${this.num(n.strength, 0)} %)` : ""}</option>`).join("")}<option value="">${t.other}</option></select></label>
        <div data-key="own" ${e.ssid ? "hidden" : ""}>${field("ssid", t.ssid, "text", "")}</div>
        ${field("password", t.wifiPassword, "password", "", t.passwordHint)}
        ${this._ipFields(e)}
      </fieldset>
      <div class="ask" data-key="ask" role="alert" ${e.sure && !e.sent ? "" : "hidden"}>${I.alert}<p>${e.sure ? esc(t.wifiAsk(e.name)) : ""}</p></div>
      <p class="bad" data-key="fail" role="alert" ${e.fail ? "" : "hidden"}>${esc(e.fail || "")}</p>
      <div class="acts" data-key="acts" ${e.sent ? "hidden" : ""}><button type="button" class="btn first" data-do="scan" ${e.sure ? "hidden" : ""} ${e.busy ? "disabled" : ""}>${t.rescan}</button><button type="button" class="btn" data-do="${e.sure ? "back" : "close"}" ${e.busy ? "disabled" : ""}>${e.sure ? t.back : t.cancel}</button><button class="btn go" ${e.busy ? "disabled" : ""}>${e.sure ? t.wifiDo : t.next}</button></div></form>`;
  }
  _valuesForm(e) {
    const t = this.t, h = this._hass, bad = e.errors || {}, now = id => id && h.states[id] ? this._text(h.states[id]) : "–"; if (!e.lists) return "";
    const label = this._names(), point = this._point(), dis = e.busy ? "disabled" : "";
    const hint = k => bad[k] ? t.err[bad[k]] : e.wrong.includes(k) ? this._misfit(k, e.old[k]) : !e.sel[k] ? t.valuesHint[k] : k === "session_energy" && this._counter(e.sel[k]) ? `${t.now(now(e.sel[k]))}. ${t.counter}` : t.now(k === "vehicle" ? this._car(h.states[e.sel[k]]) : now(e.sel[k]));
    const field = k => `<label class="f" data-key="${k}"><span>${label[k]}</span><select data-link="${k}" ${e.busy ? "disabled" : ""}>${e.lists[k]}</select><small class="num ${bad[k] || e.wrong.includes(k) ? "bad" : ""}">${esc(hint(k))}</small></label>`;
    const off = point && point.off && Object.keys(point.off).length ? `<div class="f" data-key="off"><p>${t.evccOff}</p><button class="btn first" data-do="enable" ${e.busy ? "disabled" : ""}>${t.evccOn}</button></div>` : e.waits ? `<p data-key="waits" role="status">${t.evccWait}</p>` : "";
    const all = () => Object.entries(GROUPS).map(([g, keys]) => { const open = e.open.has(g);
        return `<section class="kinds" data-key="g-${g}"><button class="fold" data-group="${g}" aria-expanded="${open}"><span><b>${t.groups[g]}</b><small>${t.linkedOf(keys.filter(k => e.sel[k]).length, keys.length)}</small></span>${I.more}</button>${open ? keys.map(field).join("") : ""}</section>`; }).join("");
    // What the charging point has is only shown; the rest can be chosen.
    const fixed = () => { const rest = LINKS.filter(k => e.sel[k] !== point[k] || !this._live(point, k)), open = e.open.has("rest");
      return `<section class="kinds" data-key="fixed"><span class="label">${esc(t.sources[point.src].from(point.name))}</span><div>${LINKS.filter(k => !rest.includes(k)).map(k => `<div class="line" data-key="${k}"><span>${label[k]}</span><span><b class="num">${esc(this._value(k, e.sel[k]))}</b></span></div>`).join("")}</div></section>
        ${rest.length ? `<section class="kinds" data-key="rest"><button class="fold" data-group="rest" aria-expanded="${open}"><span><b>${t.sources[point.src].not}</b><small>${rest.map(k => label[k]).join(", ")}</small></span>${I.more}</button>${open ? `<p>${t.sources[point.src].notText}</p>${rest.map(field).join("")}` : ""}</section>` : ""}`; };
    const picks = src => { const list = e.points.filter(p => p.src === src), s = t.sources[src]; return list.length ? `<div class="f" data-key="points-${src}"><span>${s.take}</span><div class="picks">${list.map(p => `<button class="pick" data-key="${esc(p.dev)}" data-point="${esc(p.dev)}" aria-pressed="${p === point}" ${e.busy ? "disabled" : ""}><b>${esc(p.name)}</b><small class="num">${t.evccNow} ${esc(now(p.charge_power))}${p.taken ? `, ${esc(t.taken(p.taken))}` : ""}</small></button>`).join("")}</div>${s.hint ? `<small>${s.hint}</small>` : ""}</div>` : ""; };
    return `${SOURCES.map(picks).join("")}
      ${off}${e.free ? all() : point ? fixed() : ""}
      ${e.sure ? `<div class="ask" data-key="ask" role="alert">${I.alert}<p>${t.unlinkAsk}</p></div>` : ""}
      <p class="bad" data-key="fail" role="alert" ${e.fail ? "" : "hidden"}>${esc(e.fail || "")}</p>
      ${e.sure ? `<div class="acts" data-key="acts-sure"><button class="btn" data-do="back">${t.back}</button><button class="btn sure" data-do="unlink">${t.unlink}</button></div>`
        : `${e.free && !e.linked ? "" : `<div class="links" data-key="more">${e.free ? "" : `<button class="link" data-do="free" ${dis}>${point ? t.free : t.freePick}</button>`}${e.linked ? `<button class="link" data-do="ask" ${dis}>${t.unlink}</button>` : ""}</div>`}
      <div class="acts" data-key="acts"><button class="btn" data-do="close" ${dis}>${t.cancel}</button>${e.free || point ? `<button class="btn go" data-do="save" ${dis}>${e.busy || t.save}</button>` : ""}</div>`}`;
  }
  _eebus(b, e) {
    const t = this.t, m = (this._ctrl[b.id] || {}).manager || {}, sure = (ask, go) => `<div class="ask" data-key="ask" role="alert">${I.alert}<p>${ask}</p></div><div class="acts" data-key="acts-sure"><button class="btn" data-do="back">${t.back}</button>${go}</div>`, i = e.info, name = d => d.device_name || d.ship_id || d.brand || d.ski, kind = d => [d.brand, d.model].filter(Boolean).join(" ");
    const row = (label, v, cls = "") => v ? `<div><dt>${label}</dt><dd class="${cls}">${esc(v)}</dd></div>` : "", ski = v => row(t.skiOwn, v, "ski");
    const fail = e.fail ? `<p class="bad" data-key="fail" role="alert">${esc(e.fail)}</p>` : "", note = e.note ? `<p data-key="note" role="status">${esc(e.note)}</p>` : "";
    if (e.busy) return `${note}${this._busy(e.busy)}`;
    if (!i) return `${note}${fail}<div class="acts" data-key="retry"><button class="btn" data-do="search">${t.retry}</button></div>`;
    if (b.own) return `${note}<p data-key="own">${t.ownOn}</p><dl data-key="paired">${row(t.state, m.connected ? t.eebusUp : t.eebusDown)}${ski(i.own_ski)}</dl>${fail}${e.sure ? sure(t.ownStopAsk, `<button class="btn sure" data-do="ownstop">${t.ownStop}</button>`) : `<div class="acts" data-key="acts"><button class="btn" data-do="ask">${t.ownStop}</button></div>`}`;
    if (e.sure === "own") return sure(t.ownAsk, `<button class="btn go" data-do="ownstart">${t.ownDo}</button>`);
    if (i.paired) return `${note}<dl data-key="paired">${row(t.state, i.connected ? t.eebusUp : t.eebusDown)}${row(t.name, [name(i.paired), kind(i.paired) && `(${kind(i.paired)})`].filter(Boolean).join(" "))}${row(t.skiDevice, i.paired.ski, "ski")}${ski(i.own_ski)}</dl>
      ${e.sure ? `<div class="ask" data-key="ask" role="alert">${I.alert}<p>${esc(t.unpairAsk(name(i.paired)))}</p></div>` : ""}${fail}
      <div class="acts" data-key="acts-${!!e.sure}">${e.sure ? `<button class="btn" data-do="back">${t.back}</button><button class="btn sure" data-do="unpair">${t.unpair}</button>` : `<button class="btn" data-do="ask">${t.unpair}</button>`}</div>${e.sure ? "" : `<p class="hint" data-key="taken">${t.ownTaken}</p>`}`;
    const list = e.found || [], pick = list.find(d => d.ski === e.pick);
    const own = m.on === undefined ? "" : m.blocked === "coils" ? `<p class="hint" data-key="self">${t.ownCoils}</p>` : `<div class="f" data-key="self"><span>${t.own}</span><p>${t.ownText}</p><div class="acts"><button class="btn ${pick ? "" : "go"}" data-do="askown">${t.ownDo}</button></div></div>`;
    return `${note}${fail}${own}${list.length ? `<div class="f" data-key="found"><span>${t.found}</span><div class="picks">${list.map(d => `<button class="pick" data-key="${esc(d.ski)}" data-pick="${esc(d.ski)}" aria-pressed="${d === pick}"><b>${esc(name(d))}</b><small>${esc(kind(d))}</small></button>`).join("")}</div></div>` : e.fail ? "" : `<p data-key="none">${t.foundNone}</p>`}
      ${pick ? `<div class="ask" data-key="compare">${I.alert}<div><p>${t.compare}</p><p class="ski">${esc(pick.ski)}</p></div></div>` : ""}
      <dl data-key="own">${ski(i.own_ski)}</dl>
      <div class="acts" data-key="acts"><button class="btn first" data-do="search">${t.rescan}</button>${pick ? `<button class="btn go" data-do="pair">${t.pair}</button>` : ""}</div>`;
  }
  _settings(boxes, box) {
    const diag = this._mayDiagnose();
    const t = this.t, seg = (key, list, now) => `<div class="seg" role="group">${list.map(v => `<button data-${key}="${v}" aria-pressed="${v === now}">${t[v]}</button>`).join("")}</div>`;
    const select = (b, key, label) => { const s = b.st(key); if (!s) return ""; const o = s.attributes.options || [];
      return `<div class="row"><span>${label}</span><select data-entity="${b.ids[key]}" data-value="${esc(s.state)}" aria-label="${label}, ${esc(b.name)}" ${DEAD.has(s.state) && !o.length ? "disabled" : ""}>${(o.includes(s.state) ? o : [s.state, ...o]).map(x => `<option value="${esc(x)}" ${x === s.state ? "selected" : ""}>${DEAD.has(x) ? "–" : esc(x)}</option>`).join("")}</select></div>`; };
    const part = (key, title, rows) => rows.trim() ? `<section class="card group" data-key="${key}"><h2>${title}</h2>${rows}</section>` : "";
    const fact = (key, label) => box.st(key) ? `<div class="row"><span>${label}</span><b class="num">${esc(this._text(box.st(key)))}</b></div>` : "";
    const add = `<a class="chip" href="${CONFIG_URL}">${I.plus}${boxes.length ? t.boxes : t.add}</a>`;
    const look = part("look", t.look, `<div class="row wrap"><span>${t.color}</span>${seg("color", COLORS, this._look.color)}</div><p class="hint">${t.lookFoot}</p>`);
    if (!box) return `<div class="bar">${add}</div><div class="sets"><div>${look}</div></div>`;
    // One wallbox at a time. The cards stand in fixed columns, so nothing jumps to another place when one opens.
    const b = box, id = b.id, r = b.ids.reboot;
    const net = part(`net-${id}`, t.parts.net, `${this._setup(b, "wifi", "wlan")}${this._setup(b, "lan", "lan")}${this._setup(b, "cellular", "cellular")}${this._setup(b, "hotspot", "hotspot")}${this._setup(b, "eebus", "eebus")}`);
    const charge = part(`charge-${id}`, t.parts.charge, `${this._setup(b, "values")}${this._setupOwn(b, "price")}${this._setupOwn(b, "notify")}${this._setup(b, "load", "load_management")}${fact("authorization", t.rfid)}`);
    const device = part(`device-${id}`, t.parts.device, `${select(b, "language", t.language)}${select(b, "temperature_unit", t.unit)}${this._setupOwn(b, "password")}
      ${r ? `<div class="row"><span>${t.reboot}<small>${t.rebootSub}</small></span><button class="btn ${this._sure === r ? "sure" : ""}" data-reboot="${r}" ${b.online ? "" : "disabled"}>${this._sure === r ? t.rebootSure : t.rebootDo}</button></div>` : ""}${this._setupOwn(b, "restart")}`);
    const about = part(`about-${id}`, t.parts.about, `${fact("firmware", t.firmware)}${fact("commboard_serial", t.commboard)}${fact("powerboard_serial", t.powerboard)}
      ${diag && b.entry ? `<div class="row"><span>${t.diag}<small>${t.diagSub}</small></span><button class="btn" data-diag="${esc(b.entry)}">${t.diagDo}</button></div>` : ""}
      <div class="links"><a class="link" href="/config/devices/device/${esc(id)}">${t.device}</a><a class="link" href="${CONFIG_URL}">${t.configure}</a></div>`);
    const check = this._checkup(b), w = Math.min(this.clientWidth || 800, 1400) - 32, cols = w >= WIDE ? [[net, look], [charge, device], [check, about]] : w >= 700 ? [[check, net, about], [charge, device, look]] : [[check, charge, net, device, about, look]];
    return `<div class="bar">${this._pick(boxes, box)}${add}</div>
      <div class="sets" data-key="sets-${cols.length}" data-box-id="${esc(id)}" style="--n:${cols.length}">${cols.map(c => `<div>${c.join("")}</div>`).join("")}</div>`;
  }
}

if (!customElements.get("openwallbox-panel")) customElements.define("openwallbox-panel", OpenWallboxPanel);
