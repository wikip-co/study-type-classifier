---------------------- MODULE DesignPath ----------------------
VARIABLES stage, validRecord, checked
vars == <<stage, validRecord, checked>>
Init == /\ stage = "start" /\ validRecord \in BOOLEAN /\ checked = FALSE
Gate == /\ stage = "start"
        /\ stage' = IF validRecord THEN "yes" ELSE "no"
        /\ UNCHANGED <<validRecord, checked>>
Work == /\ stage = "yes" /\ stage' = "work"
        /\ UNCHANGED <<validRecord, checked>>
Check == /\ stage = "work" /\ stage' = "check"
         /\ checked' \in BOOLEAN /\ UNCHANGED validRecord
Finish == /\ stage = "check"
          /\ stage' = IF checked THEN "done" ELSE "failed"
          /\ UNCHANGED <<validRecord, checked>>
Stop == /\ stage \in {"done", "no", "failed"} /\ UNCHANGED vars
Fallback == /\ stage = "work" /\ stage' = "check"
        /\ checked' = TRUE /\ UNCHANGED validRecord
Next == Fallback \/ Gate \/ Work \/ Check \/ Finish \/ Stop
Prerequisite == stage \in {"yes", "work", "check", "done"} => validRecord
Completion == stage = "done" => (validRecord /\ checked)
NoFalseSuccess == stage = "failed" => ~checked
========================================================================
