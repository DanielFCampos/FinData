import logging
import time
from functools import wraps

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="[%(asctime)s] [%(levelname)s] %(message)s",
)

logger = logging.getLogger(__name__)


def retry(tries=2, delay=1, backoff=2):
    """
    Function to retry calling the decorated function using an exponential backoff

    Adapted from: http://www.saltycrane.com/blog/2009/11/trying-out-retry-decorator-python/
    Original from: http://wiki.python.org/moin/PythonDecoratorLibrary#Retry
    Found at: https://stackoverflow.com/questions/9446387/how-to-retry-urllib2-request-when-fails

    Parameters:
    :param tries: number of times to try (not retry) before giving up
    :type tries: int
    :param delay: initial delay between retries (in seconds)
    :type delay: int
    :param backoff (int): backoff multiplier e.g. 2 will double the delay each retry
    :type backoff: int
    """

    def deco_retry(f):
        @wraps(f)
        def f_retry(*args, **kwargs):
            mtries, mdelay = tries, delay

            while mtries > 1:
                try:
                    return f(*args, **kwargs)
                except Exception as err:
                    msg = (
                        "Attempt %d out of %d - Retrying in %d seconds.. Error: %s"
                        % ((tries - mtries + 2), tries, mdelay, str(err))
                    )
                    logger.warning(msg)

                time.sleep(mdelay)
                mtries -= 1
                mdelay *= backoff

            return f(*args, **kwargs)

        return f_retry

    return deco_retry
