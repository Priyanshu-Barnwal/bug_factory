### Author checklist for this pull request
🚨 Code Review Checklist (Mandatory) :

- [X]  Ensure Git branching and commit message guidelines followed.
- [X]  Ensure no conflicts in the pull request and pull is taken from origin branch.
- [X]  Ensure good naming convention is followed for variables, constants, functions, classes, and package as defined in

    | # | Guideline (GDL)                       |
    |:-:|:--------------------------------------|
    | 1 | GDL-005 Coding Standards – Java       |
    | 2 | GDL-006 Coding Standards – JavaScript |
    | 3 | GDL-007 Coding Standards - PLSQL      |

    Use domain-based naming conventions like caseObject, reportObject, signalObject.
- [X]  Ensure proper logging information (info, error, or debug).
- [X]  Ensure code styling, code alignment, proper spacing, code comments, and error handling. Ensure the best and proper data type used instead of using “def “(in groovy) or any generic data type.
- [X]  Ensure code additions pass linting checks and unit tests, ensuring sufficient coverage to prevent disruptions to existing functionality.
- [X]  Ensure unit test added/updated.
- [X]  Ensure IDE (in-built) feature of code inspection is performed, and changes will not introduce redundant code, and code formatting issues.
- [X]  Ensure code performance when loops are involved, and provide evidence when required.
- [X]  Ensure new configurable parameter(s) is/are as per design changes and there is no duplicate parameter added.
- [X]  Ensure removal of method/variable is covered properly along with usage removal.
- [X]  Ensure code changes are as per design and requirement. Ensure change impact is assessed across the products.


### Reviewer checklist for this pull request
🚨 Reviewer Checklist (Mandatory) :

- [X]  The Git branching and commit message guidelines are followed.
- [X]  There are no conflicts in the pull request and pull is taken from origin branch.
- [X]  A good naming convention is followed for variables, constants, functions, classes, and packages as defined in
    
    | # | Guideline (GDL)                       |
    |:-:|:--------------------------------------|
    | 1 | GDL-005 Coding Standards – Java       |
    | 2 | GDL-006 Coding Standards – JavaScript |
    | 3 | GDL-007 Coding Standards - PLSQL      |

- [X]  The proper logging information is added within method(s) (info, error, or debug).
- [X]  The code styling, code alignment, proper spacing, code comments, and error handling is ensured. The best and proper data type is used instead of using “def “(in groovy) or any generic data type.
- [X]  The code additions are pass linting checks and unit tests, ensuring sufficient coverage to prevent disruptions to existing functionality.
- [X]  The unit test(s) is/are added/updated as per requirement and design.
- [X]  The DRY principle is followed.
- [X]  The code performance is reviewed where loops/threads are involved, and evidence(s) is attached to the PR when required.
- [X]  New configurable parameter(s) is/are as per design changes and there is no duplicate parameter.
- [X]  The removal of method/variable is covered properly along with usage removal.
- [X]  The code changes including UX/UI is/are as per design and requirement.
- [X]  The security review is performed and is in alignment with “WI-008 Secure Coding Practices”.
- [X]  The change impact is assessed across the products.
