/* Fictional in-memory row-delivery experiment; no database file. */
#include "duckdb.h"
#include <stdio.h>
#include <stdlib.h>

#define CHECK(call) do { if ((call)!=DuckDBSuccess) { fputs("native operation failed\n",stderr);exit(1); } } while(0)

static void run(duckdb_connection con,const char *name,const char *alias,const char *cte,int comma) {
    const char *input=alias?alias:"appended_data";
    char sql[512];
    snprintf(sql,sizeof(sql),"WITH %s AS (SELECT 1 AS id, 75 AS val UNION ALL SELECT 2,25) INSERT INTO target SELECT id,val FROM %s",cte,input);
    CHECK(duckdb_query(con,"DELETE FROM target",NULL));
    duckdb_logical_type types[2]={duckdb_create_logical_type(DUCKDB_TYPE_INTEGER),duckdb_create_logical_type(DUCKDB_TYPE_INTEGER)};
    duckdb_appender app=NULL;
    const char *columns[2]={"id","val"};
    CHECK(duckdb_appender_create_query(con,sql,2,types,alias,columns,&app));
    duckdb_destroy_logical_type(&types[0]);duckdb_destroy_logical_type(&types[1]);
    CHECK(duckdb_append_int32(app,1));CHECK(duckdb_append_int32(app,25));CHECK(duckdb_appender_end_row(app));
    CHECK(duckdb_append_int32(app,2));CHECK(duckdb_append_int32(app,75));CHECK(duckdb_appender_end_row(app));
    CHECK(duckdb_appender_flush(app));CHECK(duckdb_appender_destroy(&app));
    duckdb_result result;
    CHECK(duckdb_query(con,"SELECT id,val FROM target ORDER BY id",&result));
    printf("%s{\"case\":\"%s\",\"rows\":[",comma?",":"",name);
    for(idx_t i=0;i<duckdb_row_count(&result);i++){
        printf("%s[%d,%d]",i?",":"",duckdb_value_int32(&result,0,i),duckdb_value_int32(&result,1,i));
    }
    printf("],\"all_calls_success\":true}");
    duckdb_destroy_result(&result);
}
int main(void) {
    duckdb_database db=NULL;duckdb_connection con=NULL;
    CHECK(duckdb_open(NULL,&db));CHECK(duckdb_connect(db,&con));
    CHECK(duckdb_query(con,"CREATE TABLE target(id INTEGER,val INTEGER)",NULL));
    printf("{\"duckdb\":\"%s\",\"cases\":[",duckdb_library_version());
    run(con,"default_control",NULL,"other",0);
    run(con,"default_collision",NULL,"appended_data",1);
    run(con,"explicit_control","incoming","other",1);
    run(con,"explicit_collision","incoming","incoming",1);
    run(con,"case_collision","incoming","INCOMING",1);
    puts("]}");duckdb_disconnect(&con);duckdb_close(&db);
    return 0;
}
