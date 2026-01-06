
def format_table(tables):
    rows=[]
    row=[]
    currentRow=0
    for tPos,table in enumerate(tables):
        currentCol=0
        for c in table["cells"]:
            rowI=c["row_index"]
            colI=c["column_index"]
            if tPos==0 and rowI==0:
                continue
            content=c["content"]
            if rowI != currentRow:
                currentRow=rowI
                currentCol=0
                if len(row)>9:
                    rows.append(row)
                #row=[tPos,rowI]
                row=[]
            if colI>=2:
                cont=content.split(" ")
            elif colI==1:
                posYes=0
                posNo=0
                if " Yes" in content:
                    posYes=content.find(" Yes")
                    cont=[content]
                if " No" in content:
                    posNo=content.find(" No")
                    cont=[content]
                if posNo==0 and posYes==0:
                    cont=[content]
                else:
                    if posYes<posNo:
                        cont=[content[:posYes].strip(),*content[posYes:].strip().split(" ")]
                    else:
                        cont=[content[:posNo].strip(),*content[posNo:].strip().split(" ")]
            else:
                cont=[content]
            for c in cont:
                row.append(c)
                currentCol+=1
    return rows