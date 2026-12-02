from typing import List, Dict, Tuple

from base.databasecommon2 import DatabaseCommon
from interface.interfaces import XDepotPosition, XDelta, XWpGattung, XAllocation, XEtf
from imon.definitions import DATABASE


class InvestMonitorData( DatabaseCommon ):
    def __init__( self ):
        DatabaseCommon.__init__( self, DATABASE )

    def getDepotPositions( self, flag_displ=1 ) -> List[XDepotPosition]:
        sql = "select pos.id, isin, ticker, wkn, basic_index, name, gattung, ter, waehrung, flag_acc, beschreibung, " \
              "toplaender, topsektoren, topfirmen, anteil_usa, letzte_aktualisierung, " \
              "dep.id as depot_id, dep.bank, dep.nr as depot_nr, dep.vrrkto as depot_vrrkto " \
              "from depotposition pos " \
              "inner join depot dep on dep.id = pos.depot_id " \
              "where flag_displ = %d " \
              "order by wkn " % flag_displ
        xlist = self.readAllGetObjectList( sql, XDepotPosition )
        return xlist



    # def getDepotPosition( self, ticker:str ) -> XDepotPosition:
    #     sql = "select pos.id, isin, ticker, wkn, basic_index, name, gattung, ter, waehrung, flag_acc, beschreibung, " \
    #           "toplaender, topsektoren, topfirmen, anteil_usa, " \
    #           "dep.id as depot_id, dep.bank, dep.nr as depot_nr, dep.vrrkto as depot_vrrkto " \
    #           "from depotposition pos " \
    #           "inner join depot dep on dep.id = pos.depot_id " \
    #           "where ticker = '%s' " % ticker
    #     x = self.readOneGetObject( sql, XDepotPosition )
    #     return x

    def getDeltas( self, wkn:str ) -> List[XDelta]:
        sql = "select id, wkn, delta_stck, delta_datum, preis_stck, verkauft_stck, verkaufskosten, bemerkung, " \
              "delta_stck*preis_stck as order_summe " \
              "from delta " \
              "where wkn = '%s' " \
              "order by delta_datum desc " % wkn
        deltalist = self.readAllGetObjectList( sql, XDelta )
        return deltalist

    def getAllDeltas2( self, startDay:str, flag_displ=1 ) -> List[XDelta]:
        sql = "select delta.wkn, delta_stck, delta_datum, preis_stck, verkauft_stck, verkaufskosten, " \
              "round(delta_stck*preis_stck) as order_summe " \
              "from delta delta " \
              "inner join depotposition dp on dp.wkn = delta.wkn " \
              "where delta_datum >= '%s' and dp.flag_displ = %d " \
              "order by delta_datum asc " % (startDay, flag_displ)
        deltalist = self.readAllGetObjectList( sql, XDelta )
        return deltalist

    def getKaeufe( self, wkn:str ) -> List[XDelta]:
        sql = "select id, wkn, delta_stck, delta_datum, preis_stck, verkauft_stck, bemerkung " \
              "from delta " \
              "where wkn = '%s' " \
              "and delta_stck > 0 " \
              "order by delta_datum asc " % wkn
        deltalist = self.readAllGetObjectList( sql, XDelta )
        return deltalist

    def getAllDeltas( self, distributingOnly=False, flag_displ=1, sort_order="desc" ) -> List[XDelta]:
        sql = "select delta.id, delta.delta_stck, delta.delta_datum, delta.preis_stck, " \
              "delta.verkauft_stck, delta.verkaufskosten, " \
              "delta.bemerkung, delta_stck*preis_stck as order_summe, " \
              "dp.name, dp.depot_id, delta.wkn, dp.isin, dp.ticker " \
              "from delta delta " \
              "inner join depotposition dp on dp.wkn = delta.wkn " \
              "where dp.flag_displ = %d " % flag_displ
        if distributingOnly:
            sql += " and dp.flag_acc = 0 "
        sql += "order by delta.delta_datum %s, delta.id %s " % (sort_order, sort_order)
        deltalist = self.readAllGetObjectList( sql, XDelta )
        return deltalist

    def getAllMyTickers( self ) -> List[str]:
        sql = "select ticker " \
              "from depotposition pos " \
              "where flag_displ = 1 "
        tupleList = self.read( sql )
        tickerlist = [tpl[0] for tpl in tupleList]
        return tickerlist

    def getAllWknAndTickers( self, distributingOnly=False, flag_displ=1 ) -> List[Dict]:
        sql = "select wkn, ticker " \
              "from depotposition " \
              "where flag_displ = %d " % flag_displ
        if distributingOnly:
            sql += " and flag_acc = 0 "
        dictlist = self.readAllGetDict( sql )
        return dictlist

    def getGattungen( self, flag_displ=1 ) -> List[XWpGattung]:
        sql = ("select distinct gattung from depotposition "
               "where flag_displ = %d " % flag_displ)
        gattunglist = self.readAllGetObjectList( sql, XWpGattung )
        return gattunglist

    def getLaender( self ) -> List[str]:
        sql = ("select distinct  name from allokation "
               "where typ = 'Land' "
               "order by name")
        dictlist = self.readAllGetDict(sql)
        llist = [d["name"] for d in dictlist]
        return llist

    def getSektoren( self ) -> List[str]:
        sql = ("select distinct  name from allokation "
               "where typ = 'Sektor' "
               "order by name")
        dictlist = self.readAllGetDict(sql)
        slist = [d["name"] for d in dictlist]
        return slist

    def insertDelta( self, delta:XDelta ):
        """
        Der Insert ist entweder ein Kauf oder ein Verkauf.
        Das Feld verkauft_stck spielt beim Insert nie eine Rolle, deswegen bleibt es hier unberücksichtigt
        :param delta:
        :return:
        """
        if not delta.bemerkung: bemerkung = "NULL"
        else: bemerkung = "'%s'" % delta.bemerkung
        sql = "insert into delta " \
              "(wkn, delta_stck, delta_datum, preis_stck, verkaufskosten, bemerkung) " \
              "values " \
              "( '%s', %d, '%s', %.3f, %.2f, %s )" % ( delta.wkn, delta.delta_stck, delta.delta_datum, delta.preis_stck,
                                                       delta.verkaufskosten, bemerkung )
        self.write( sql )

    def updateDelta( self, delta:XDelta ):
        if not delta.bemerkung: bemerkung = "NULL"
        else: bemerkung = "'%s'" % delta.bemerkung
        sql = "update delta " \
              "set delta_stck = %d, " \
              "delta_datum = '%s', " \
              "preis_stck = %.3f, " \
              "verkauft_stck = %d, " \
              "verkaufskosten = %.2f," \
              "bemerkung = %s " \
              "where id = %d " % ( delta.delta_stck, delta.delta_datum, delta.preis_stck, delta.verkauft_stck,
                                   delta.verkaufskosten, bemerkung, delta.id )
        self.write( sql )

    def updateDeltaVerkaufteStuecke( self, delta_id:int, verkauft_stck:int ):
        sql = "update delta " \
              "set verkauft_stck = %d " \
              "where id = %d " % (verkauft_stck, delta_id)
        self.write( sql )

    def updateAnteilUSA( self, wkn:str, anteil:float ):
        sql = ("update depotposition "
               "set anteil_usa = %.2f "
               "where wkn = '%s' " % (anteil, wkn))
        self.write(sql)

    def insertExchangeRate( self, yyyy_mm_dd:str, base:str, target:str, rate:float ):
        sql = "insert into exchangerates (date, base, target, rate) " \
            "VALUES " \
            "('%s', '%s', '%s', %.6f) " % (yyyy_mm_dd, base, target, rate)
        self.write( sql )

    def getAllExchangeRates( self ) -> List[Tuple]:
        sql = "select date, base, target, rate from exchangerates order by date desc "
        allrows = self.read( sql )
        return allrows

    def getLatestDate( self ) -> str or None:
        sql = "select max(date) from exchangerates "
        latestRow = self.read( sql )
        #if len(latestRow) > 0:
        ret = latestRow[0][0]
        return "" if not ret else ret

    def existRates( self, day:str ) -> bool:
        sql = ("select count(*) as cnt from exchangerates "
               "where date = '%s' " % day )
        tupleList = self.read( sql )
        return tupleList[0][0] > 0

    def getAllocations( self, wkn:str ) -> List[XAllocation]:
        sql = ("select id, wkn, typ, name, prozent "
               "from allokation "
               "where wkn = '%s' "
               "order by typ, prozent desc " % wkn)
        alloclist = self.readAllGetObjectList( sql, XAllocation )
        return alloclist

    def getFondsByAllocationName( self, name:str ) -> List[XEtf]:
        """
        Liefert eine Liste der Allokationen vom Typ <typ> und dem Namen <name>
        """
        name = name + "%"
        sql = ("select a.id, a.wkn, a.typ as alloc_typ, a.name as alloc_name, a.prozent as anteil_alloc_wkn,  "
               "dp.name as etf_name, dp.gattung as etf_gattung, dp.basic_index, dp.waehrung,"
               "dp.letzte_aktualisierung "
               "from allokation a "
               "INNER join depotposition dp on a.wkn = dp.wkn "
               "where a.name like '%s' " % name)
        etflist = self.readAllGetObjectList( sql, XEtf )
        return etflist

    def getAllocatedCountries( self ) -> List[str]:
        """
        Liefert eine Liste der Länder, in denen investiert wurde
        """
        sql = ("select distinct name "
               "from allokation where typ = 'Land'"
               "order by name")
        laenderdict = self.readAllGetDict(sql)
        laenderlist = [d["name"] for d in laenderdict]
        return laenderlist

    def insertAllocation( self, wkn:str, typ:str, name:str, prozent:float ):
        if prozent == 0:
            sProz = "NULL"
        else:
            sProz = "'" + str(prozent) + "'"
        sql = ("insert into allokation "
               "(wkn, typ, name, prozent) "
               "values "
               "('%s', '%s', '%s', %s) " % (wkn, typ, name, sProz))
        self.write( sql )

    def deleteAllocations( self, wkn:str ):
        sql = ("delete from allokation "
               "Where wkn = '%s' " %wkn)
        self.write(sql)

    def updateLetzteAktualisierung( self, wkn:str, datum:str ):
        sql = ("update depotposition "
               "set letzte_aktualisierung = '%s' "
               "where wkn = '%s' " % (datum, wkn))
        self.write(sql)

######################################################################################
######################################################################################
def test6():
    data = InvestMonitorData()
    ll = data.getAllDeltas2("2020-01-01", flag_displ=1)
    print(ll)


def test5():
    data = InvestMonitorData()
    etflist = data.getFondsByAllocationName("USA")
    print( etflist )

def test3():
    data = InvestMonitorData()
    alloclist = data.getAllocations("A1T8FU")
    print(alloclist)

def test2():
    data = InvestMonitorData()
    yesno = data.existRates( "2025-10-22" )
    latest = data.getLatestDate()
    allrows = data.getAllExchangeRates()
    print( data )

def test():
    data = InvestMonitorData()
    li = data.getAllWknAndTickers( distributingOnly=True )

    li = data.getAllDeltas( distributingOnly=False )
    print( li )
    #l = data.getDepotPositions()
    strlist = data.getAllMyTickers()
    print( strlist )
    deltalist = data.getDeltas( "WTEM.DE" )
    print( deltalist )

if __name__ == "__main__":
    test6()