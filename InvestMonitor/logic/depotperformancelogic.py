from typing import Dict, List

from data.db.investmonitordata import InvestMonitorData
from imon.enums import Period, Performance, AllowedPeriods
from interface.interfaces import XDepotPerformanceData, XDelta, XDepotPosition
from logic.imonlogic import ImonLogic


class DepotPerformanceLogic:
    def __init__(self):
        ### NUR FÜR ENTWICKLUNG - MUSS SPÄTER RAUS - brauchen wir jetzt, damit die statischen Variablen
        ###                                          von ImonLogic geladen werden
        self._imonLogic = ImonLogic()
        self._imonLogic._ensureDataLoaded()
        ################### ENDE NUR FÜR ENTWICKLUNG
        self._db = InvestMonitorData()
        self._deppos:List[XDepotPosition] = None
        self._invest:List[int] = None # Liste mit dem Gesamtwert des Depots zu Kaufpreisen zu jedem tradingDay
        self._perform:List[int] = None # Liste mit dem Gesamtwert des Depots zu Kursen des jeweiligen tradingDays
        self._rendite:List[float] = None
        self._deltaBetrag:Dict = None # Enthält nur die Tage, an denen sich der Depotbestand geändert hat
            # Struktur:
            # { "2021-12-01": 25000,
            #   "2022-02-05": -12000,
            #   ...
            # }
        self._deltaStck:Dict = None # Enthält nur die Tage, an denen sich der Depotbestand geändert hat
            # Struktur:
            # { "2021-12-01": {"A023ER": 100, "NL45ZZU": 30, ...}
            #   "2022-02-05": {"A0RPWH": -25, ...}
            #   ...
            # }
        self._deltaStck2:Dict = None # Der Dict im Value-Teil enthält nur die Tage,
                                     # an denen sich der Depotbestand geändert hat
            # Struktur:
            # {"A0RPWH":  {"2021-12-01": 400, "2022-03-16": 167, ...},
            # {"NK45ZUU": {"2024-08-08": 817, ...}}

    def _ensureDataLoaded( self, etf_art:Performance, flag_displ=1 ):
        if self._deltaBetrag is None:
            self._loadDeppos(flag_displ)
            self._loadAllDeltas(flag_displ)
            self._createInvestList()
            self._createPerformanceList()
            self._createRenditeList()

    def _loadDeppos( self, flag_displ=1 ):
        """
        Lädt die Depotpositionen, die relevant sind: wenn flag_displ==1, nehmen wir ImonLogic.all_deppos;
        wenn flag_displ==0, ermitteln wir ALLE Deppos aus Tabelle <depotposition>.
        """
        if flag_displ==1:
            self._deppos = ImonLogic.all_deppos
        else:
            self._deppos = self._db.getDepotPositions(flag_displ)

    def _loadAllDeltas( self, flag_displ=1 ):
        """
        Lädt alle Daten der Tabelle delta in das Dictionary self._deltas. Struktur siehe __init__().
        """
        self._deltaBetrag = dict()
        self._deltaStck = dict()
        self._deltaStck2 = dict()
        all_deltas:List[XDelta] = self._db.getAllDeltas2(ImonLogic.tradingDaysIsoASC[0],
                                                         flag_displ) # sortiert nach delta_datum aufsteigend
        for delta in all_deltas:
            if not delta.delta_datum in self._deltaBetrag.keys():
                self._deltaBetrag[delta.delta_datum] = int( delta.order_summe )
                self._deltaStck[delta.delta_datum] = {delta.wkn : delta.delta_stck}
            else:
                self._deltaBetrag[delta.delta_datum] += int( delta.order_summe )
                dic = self._deltaStck[delta.delta_datum]
                if not dic:
                    dic = dict()
                if not delta.wkn in dic.keys():
                    dic[delta.wkn] = delta.delta_stck
                else:
                    dic[delta.wkn] += delta.delta_stck

            if not delta.wkn in self._deltaStck2.keys():
                self._deltaStck2[delta.wkn] = {delta.delta_datum: delta.delta_stck}
            else:
                d = self._deltaStck2[delta.wkn]
                if not delta.delta_datum in d.keys():
                    d[delta.delta_datum] = delta.delta_stck
                else:
                    d[delta.delta_datum] += delta.delta_stck

    def _createInvestList( self ):
        """
        Erstellt eine Liste mit Depot-Gesamtwerten anhand der zum Kauf-/Verkaufszeitpunkt gültigen Kurse.
        (<preis_stck> in Tabelle delta)
        Jede Listenposition korrespondiert mit der Listenposition des ImonLogic.tradingDaysIsoASC, Bsp.:
        tradingDaysIsoASC: (2021-12-01, 2021-12-02, ..., 2023-05-25, ..., ...)
        invest:            ( 500000,     5000000,   ...,  520000,    ..., ...)
        Die Einträge in der invest-Liste ändern sich nur an den Tagen, an denen Wertpapiere ge-/verkauft wurden.
        Die invest-Liste enthält wie die tradingDays-Liste alle Werte der letzten 5 Jahre.
        Vorgehen:
        1.) für den ältesten trading day (ätd) in der der tradingDaysIsoASC-Liste den Depot-Gesamtwert ermitteln:
            alle Order-Beträge, die vor oder an dem ätd angefallen sind, addieren (Verkäufe sind negative Beträge in der
            XDelta (Feld order_summe)) und an Position 0 der invest-Liste eintragen.
        2.) diese order_summe auch für die Folgetage in die invest-Liste eintragen, solange, bis sich der Gesamt-
            Depot-Bestand durch eine Order ändert. Dann wird der Depot-Wert neu ermittelt und der neue Wert
            wiederum solange in die Liste eingetragen, bis die nächste Order eintrit u.s.f.
        """
        def getDeltaWertSumme(day:str, depotWertLast:int) -> int:
            """
            Ermittelt die Summe der Order am Tag <day>.
            @param tradingDay: der zu überprüfende Tag.
            @param depotWertLast: Letzter ermittelter Depotwert. (Brauchen wir aus Performance-Gründen.)
            """
            if tradingDay in self._deltaBetrag.keys():
                deltasum = self._deltaBetrag[tradingDay]
            else:
                deltasum = 0
            return deltasum

        self._invest = list()
        depotWert = 0 # alle Ordersummen aller Order-Tage werden auf diesen depotWert addiert.
                      # Er bildet also den Gesamtwert des Depots an jedem tradingDay ab.
        for tradingDay in ImonLogic.tradingDaysIsoASC:
            depotWert += getDeltaWertSumme(tradingDay, depotWert)
            self._invest.append(depotWert)

    def _createPerformanceList( self ):
        """
        Erstellt eine Liste mit Depot-Gesamtwerten anhand der an tradingDay gültigen Kurse.
        Die Kurse stehen in XDepotPosition.closePricesEUR, die Stückzahlen des WP ergeben sich
        aus der Tabelle delta.
        """
        def getStueck(wkn:str, tradingDay:str) -> int:
            verlaufdict = self._deltaStck2[wkn] # {"A0RPWH":  {"2021-12-01": 400, "2022-03-16": 167, ...}, {...}}
            stck_gesamt = 0
            for day, stck_ in verlaufdict.items():
                if day > tradingDay:
                     return stck_gesamt
                stck_gesamt += stck_
            return stck_gesamt

        self._perform = list()
        for i in range(0, len(ImonLogic.tradingDaysIsoASC)):
            depotWert = 0
            for dp in self._deppos: # nach WKN sortiert
                # Kurs am Tag[i]:
                kurs = dp.closePricesEUR[i]
                # Stück am Tag[i]:
                stck = getStueck(dp.wkn, ImonLogic.tradingDaysIsoASC[i])
                if stck > 0 and not (kurs != kurs): # check if NaN
                    depotWert += int(round(kurs*stck))
            self._perform.append(depotWert)

    def _createRenditeList( self ):
        self._rendite = list()
        for i, p in zip(self._invest, self._perform):
            if i > 0:
                self._rendite.append(ImonLogic.getPercent(i, p, 2))
            else:
                self._rendite.append(0)
        for d, i, p, r in zip(ImonLogic.tradingDaysIsoASC, self._invest, self._perform, self._rendite):
            print(d, ": ", i, "/", p, ": ", r)

    def getDepotPerformanceData( self, period:Period=Period.oneYear,
                                 wp_art=Performance.wp_all, flag_displ=1 ) -> \
                                        (XDepotPerformanceData, XDepotPerformanceData):
        """
        Methode erzeugt 2 Schnittstellenobjekte XDepotPerformanceData: eine für das linke PerformancePanel
        (enthält die Daten für die Invest- und die Performancekurve), eine für das rechte (enthält die Daten
        für die die Renditekurve)
        :param period: one out of Period-enum
        :param wp_art: one out of Performance
        :param flag_displ: muss (derzeit) 1 sein, denn wir sind auf die ImonLogic.all_depos-Objekte angewiesen,
                            und die sind nur für sichtbare Wertpapiere vorhanden.
        :return: zwei XDepotPerformance-Objekte
        """
        if flag_displ == 0:
            raise NotImplementedError("Zur Zeit kann die Methode getDepotPerformanceData() "
                                      "nur mit flag_displ=1 aufgerufen werden.")
        self._ensureDataLoaded(wp_art, flag_displ)
        xperformdataLeft = XDepotPerformanceData()
        xperformdataRight = XDepotPerformanceData()
        # todo: aus self._deltas den Teil ermitteln, der für <period> relevant ist
        xperformdataLeft.title = ("Invest u. Entwickl. für " + wp_art.value + " Zeitraum " +
                                  AllowedPeriods.getTextFromEnum(period))
        xperformdataLeft.tradingDaysASC = ImonLogic.tradingDaysASC
        xperformdataLeft.invest = self._invest
        xperformdataLeft.perform = self._perform
        xperformdataRight.title = "Tagesgenaue Rendite"
        xperformdataRight.tradingDaysASC = ImonLogic.tradingDaysASC
        xperformdataRight.rendite = self._rendite

        return xperformdataLeft, xperformdataRight


#########################################################################################

def test2():
    l = DepotPerformanceLogic()
    x = l.getDepotPerformanceData()
    i = 0
    # for day in x.tradingDaysASC:
    #     print(day, "Depotwert nach Invest./nach Kursen: ", x.invest[i], " / ", x.perform[i])
    #     i += 1

def test():
    l = DepotPerformanceLogic()
    l._ensureDataLoaded()
    i = 0
    for day in ImonLogic.tradingDaysIsoASC:
        print( day, "Depotwert nach Invest./nach Kursen: ", l._invest[i], " / ", l._perform[i])
        i += 1
    #data:XDepotPerformanceData = l.getDepotPerformanceData(period=Period.oneYear)
    # l._loadAllDeltas()
    # for k, v in l._deltas.items():
    #     print(k, ": ", v)


if __name__ == "__main__":
    test2()