import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import java.lang.reflect.*;
import java.time.*;
import java.nio.file.*;
import java.security.MessageDigest;
import java.util.*;
public class Probe {
 public static class LocalT {public LocalTime value;}
 public static class LocalDT {public LocalDateTime value;}
 public static class OffsetT {public OffsetTime value;}
 public static class OffsetDT {public OffsetDateTime value;}
 public static class DateT {public LocalDate value;}
 public static class InstantT {public Instant value;}
 public static class ZonedT {public ZonedDateTime value;}
 public static class YearMonthT {public YearMonth value;}
 public static class MonthDayT {public MonthDay value;}
 public static class CurrencyT {public Currency value;}
 public static class ZoneOffsetT {public ZoneOffset value;}
 record Test(String name,Class<?> type,String[] candidates){}
 public static void main(String[] args)throws Exception{
  Class<?> k=Class.forName("com.openai.core.StructuredOutputsKt");
  String jarHash=HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(Files.readAllBytes(Path.of(k.getProtectionDomain().getCodeSource().getLocation().toURI()))));
  if(!jarHash.equals("aa2d2dd3d653553f4426b188ba13519e4c76b7b1f0e3374a591a3ce5a2363e00"))throw new IllegalStateException("SDK jar pin");
  Method schema=k.getDeclaredMethod("extractSchema",Class.class), parse=k.getDeclaredMethod("responseTypeFromJson",String.class,Class.class);
  ObjectMapper mapper=new ObjectMapper();
  List<Test> tests=List.of(
   new Test("LocalTime",LocalT.class,new String[]{"\"17:45:00\"","\"17:45:00-06:00\"","\"17:45:00Z\""}),
   new Test("LocalDateTime",LocalDT.class,new String[]{"\"2027-03-14T18:15:00\"","\"2027-03-14T18:15:00-06:00\"","\"2027-03-14T18:15:00Z\""}),
   new Test("OffsetTime",OffsetT.class,new String[]{"\"17:45:00-06:00\"","\"17:45:00\""}),
   new Test("OffsetDateTime",OffsetDT.class,new String[]{"\"2027-03-14T18:15:00-06:00\"","\"2027-03-14T18:15:00\""}),
   new Test("LocalDate",DateT.class,new String[]{"\"2027-03-14\"","\"2027-02-30\""}),
   new Test("Instant",InstantT.class,new String[]{"\"2027-03-15T00:15:00Z\"","\"2027-03-14T18:15:00-06:00\""}),
   new Test("ZonedDateTime",ZonedT.class,new String[]{"\"2027-03-14T18:15:00-06:00\"","\"2027-03-14T18:15:00-06:00[America/Denver]\""}),
   new Test("YearMonth",YearMonthT.class,new String[]{"\"2029-03\"","{\"month\":3,\"year\":2029}"}),
   new Test("MonthDay",MonthDayT.class,new String[]{"\"--03-14\"","{\"month\":3}"}),
   new Test("Currency",CurrencyT.class,new String[]{"\"EUR\"","{\"currencyCode\":\"EUR\"}"}),
   new Test("ZoneOffset",ZoneOffsetT.class,new String[]{"\"-05:00\"","{\"totalSeconds\":-18000}"})
  );
  List<Map<String,Object>> reports=new ArrayList<>();
  for(Test t:tests){
   JsonNode s=(JsonNode)schema.invoke(null,t.type());
   List<Map<String,Object>> cases=new ArrayList<>();
   for(String c:t.candidates()){
    Map<String,Object> row=new LinkedHashMap<>();row.put("input",mapper.readTree(c));
    try{
      Object obj=parse.invoke(null,"{\"value\":"+c+"}",t.type());
      Object val=t.type().getField("value").get(obj);
      row.put("parsed",true);row.put("value",String.valueOf(val));
    }catch(InvocationTargetException e){row.put("parsed",false);row.put("value",null);}
    cases.add(row);
   }
   reports.add(Map.of("type",t.name(),"schema",s,"cases",cases));
  }
  System.out.println(mapper.writeValueAsString(Map.of("sdk","5.12.0","sdk_jar_sha256",jarHash,"model_called",false,"types",reports)));
 }
}
